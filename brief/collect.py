"""Reuse the original NewsNow/RSS clients. No report code receives publishing credentials."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit
import yaml
from trendradar.crawler.fetcher import DataFetcher
from trendradar.crawler.rss.fetcher import RSSFetcher, RSSFeedConfig
from trendradar.ai.dedup import _normalize_title, _sanitize_title

CN = timezone(timedelta(hours=8))
FEEDS = yaml.safe_load(Path('brief/feeds.yml').read_text('utf-8'))
CATS = list(FEEDS)
RULES = [
    (4,r'加密货币|比特币|以太坊|稳定币|币安|区块链|bitcoin|crypto|ethereum|\bBTC\b|stablecoin'),
    (3,r'金价|黄金(?!周|档|时段)|贵金属|白银价格|金饰|现货金|金条|\bgold\b|bullion|precious metal'),
    (6,r'跨境电商|出海卖家|跨境物流|关税|亚马逊卖家|海外仓|temu|shopee|shein|tiktok shop|e-?commerce|tariff'),
    (5,r'人工智能|大模型|智能体|算力|英伟达|生成式|openai|deepseek|anthropic|chatgpt|gemini|claude|nvidia|\bAI\b|AI模型'),
    (2,r'央行|美联储|利率|汇率|股市|A股|美股|降息|加息|期货|国债|金融|证券|通胀|inflation|stock market|central bank|interest rates'),
]
def safe(url):
    try:
        u=urlsplit(url)
        return u.scheme in ('http','https') and bool(u.hostname) and not u.username and '\\' not in url and not re.search(r'[\x00-\x20]',url)
    except (TypeError,ValueError):
        return False

def category(title, default):
    for i,rx in RULES:
        if re.search(rx,title,re.I):
            return CATS[i]
    return default

def fetch(task):
    name,cat,cfg,age,now=task
    try:
        if 'url' in cfg:
            client=RSSFetcher([],timeout=12)
            client.max_retries=0
            items,err=client.fetch_feed(RSSFeedConfig(cfg['id'], name, cfg['url']))
            if err:
                return [],'无法读取'
            rows=[(i.title,i.url,i.published_at) for i in items]
        else:
            client=DataFetcher()
            result=client.fetch_data(cfg['id'],max_retries=0)[0]
            if not result:
                return [],'请求失败或缓存过期'
            items=json.loads(result)['items']
            if client._check_domain_safety(items,cfg.get('expected_domain','')):
                return [],'域名异常'
            rows=[(i.get('title'),i.get('url') or i.get('mobileUrl'),None) for i in items]
        out=[]
        for title,url,stamp in rows:
            if not title or not url or not safe(url):
                continue
            title=_sanitize_title(title)[:280]
            pub=''
            if stamp:
                try:
                    t=datetime.fromisoformat(stamp)
                    if t.tzinfo is None:
                        t=t.replace(tzinfo=timezone.utc)
                    t=t.astimezone(CN)
                except ValueError:
                    continue
                if not -timedelta(minutes=10) <= now-t <= timedelta(days=age):
                    continue
                pub=t.strftime('%Y-%m-%d %H:%M')
            elif 'url' in cfg:
                continue
            if name=='GoldSeek' and category(title,'')!=CATS[3]:
                continue
            out.append(dict(title=title,url=url,source=name,time=pub,cat=category(title,cat)))
        return out,'正常' if out else '无近期有效内容'
    except Exception as exc:
        return [],type(exc).__name__

def collect(now):
    base=yaml.safe_load(Path('config/config.yaml').read_text('utf-8'))
    tasks=[]
    for cat,sources in FEEDS.items():
        for name,url in sources.items():
            tasks.append((name,cat,dict(id=name,url=url),2,now))
    for cfg in base['rss']['feeds']:
        tasks.append((cfg['name'], CATS[7] if cfg['id']=='hacker-news' else CATS[1],cfg,cfg.get('max_age_days',1),now))
    for cfg in base['platforms']['sources']:
        tasks.append((cfg['name'], CATS[2] if cfg['id'] in ['cls-hot','wallstreetcn-hot'] else CATS[0],cfg,1,now))
    rows,health=[],{}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for task,(result,status) in zip(tasks,pool.map(fetch,tasks)):
            rows.extend(result)
            health[task[0]]=[len(result),status]
    if not rows:
        raise RuntimeError('所有来源均无有效新闻，保留上一期。')
    return dict(at=now.isoformat(),rows=rows,health=health)

def unique(rows):
    urls=set()
    titles={}
    out=[]
    for row in rows:
        base=row['title'].rsplit(' - ',1)[0] if 'news.google.com/' in row['url'] else row['title']
        key=_normalize_title(re.sub(r'^\d{2}:\d{2}:\d{2}\s*【', '',base))
        url=row['url'].split('#')[0]
        if not key or url in urls:
            continue
        urls.add(url)
        if key in titles:
            titles[key].setdefault('also',[]).append([row['source'],row['url']])
            continue
        titles[key]=row
        out.append(row)
    return out

if __name__=='__main__':
    data=collect(datetime.now(CN))
    Path('output').mkdir(exist_ok=True)
    Path('output/raw.json').write_text(json.dumps(data,ensure_ascii=False),'utf-8')
    print(len(data['rows']),data['health'])
