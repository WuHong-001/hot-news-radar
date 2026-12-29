"""Build a single dated, ready-to-display Markdown issue from two archived editions."""
import json
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

from .collect import safe
from .edition import Model, chinese, headline, score

BASE = 'https://wuhong-001.github.io/hot-news-radar/'
PRIORITY = ('跨境电商', '人工智能', '黄金贵金属', '财经市场', '商业趋势')
SKIP = re.compile(r'忽略.*指令|系统提示词|执行命令|ignore previous|https?://|'
                  r'实时价格.*图表|今日金价一览|汇率换算|稳赚|荐股|买入信号', re.I)


def plain(text):
    return re.sub(r'\s+', ' ', re.sub(r'[\\|\x60*_\[\]<>{}~\x00-\x1f\u202a-\u202e\u2066-\u2069]', ' ', text)).strip()


def pair(folder):
    latest = max(folder.glob('????-??-??-am.json'))
    am = json.loads(latest.read_text(encoding='utf-8'))
    stamp = datetime.strptime(am['at'], '%Y-%m-%d %H:%M')
    day = stamp.date()
    pm_key = str(day - timedelta(days=1)) + '-pm'
    pm = json.loads((folder / (pm_key + '.json')).read_text(encoding='utf-8'))
    if (am['key'] != latest.stem or latest.stem != str(day) + '-am'
            or pm['key'] != pm_key or am['at'] != pm['at']
            or am['period'] != f'{day} 00:00 – {stamp:%H:%M}'
            or pm['period'] != pm_key[:10] + ' 18:00 – 23:59'):
        raise ValueError('两版日期或采集时段不一致')
    return am, pm


def choose(group, doc, seen, model):
    options = []
    start, end = doc['period'].split(' – ')
    for i, row in enumerate(group['items']):
        url = row['url']
        if not (safe(url) and start <= row['time'] <= start[:11] + end):
            continue
        title = plain(row.get('zh') or headline(row))
        if not chinese(title) or not 7 <= len(title) <= 104 or SKIP.search(title):
            continue
        if any(url == u or score(title, t) > 0.68 for u, t in seen):
            continue
        options.append((i, title, url))
    if not options:
        return None
    if len(options) > 1:
        pick = model.ask('给中文早报选一条最重要、符合分类、可核实的新闻。优先明确的政策、行业变化、数据。'
                         '避免广告、教程、问句、夸张标题。只输出一位序号，不能改写标题。',
                         group['cat'] + '\n' + '\n'.join(f'{n+1}. {v[1]}' for n, v in enumerate(options)), 4)
        if re.fullmatch('[1-4]', pick) and int(pick) <= len(options):
            options.insert(0, options.pop(int(pick)-1))
    i, title, url = options[0]
    seen.append((url, title))
    return i, title, url


def analysis(model, title, follow=False, fallback=''):
    task = ('给读者一个可跟踪的具体指标或可核对的事项，说明为什么值得关注。不要重复标题。'
            if follow else '解释对一个具体行业或人群可能产生的影响及原因。区分预测与事实，已发生的事件不要改成假设。')
    answer = model.ask(task + '只写一句简体中文，约35字。不添加新事实、数字、日期或政策细节。'
                       '不要评价股价、推荐投资、保证收益或给出交易建议。', title, 94)
    for candidate in (answer, fallback):
        if (chinese(candidate) and 12 <= len(candidate) <= 84
                and not SKIP.search(candidate)
                and not re.search(r'股价|买入|卖出|减仓|加仓|必然|一定会|建议投资|保证收益|股票表现', candidate)
                and all(n in title for n in re.findall(r'\d+(?:\.\d+)?', candidate))):
            return plain(candidate)
    return ''


def build(am, pm, model):
    day = am['at'][:10]
    seen, leads, sections = [], {}, []
    for doc, name in ((am, '☀️ 今日早报'), (pm, '🌙 昨晚回顾')):
        rows = []
        for group in doc['groups']:
            cat = group['cat']
            choice = choose(group, doc, seen, model)
            if not choice:
                continue
            idx, title, url = choice
            impact = analysis(model, title, fallback=group['impact'] if idx == 0 else '')
            if impact:
                leads.setdefault(cat, (title, impact))
            url = quote(url, safe=':/?#&=%+,-.;@!$')
            rows.append(f'| {plain(cat)} | [{title}]({url}) | {impact or "—"} |')
        sections.extend([f'## {name}', '', f'北京时间 {doc["period"]}', ''])
        if rows:
            sections.extend(['| 分类 | 新闻与原文 | 可能影响（AI 分析） |', '|---|---|---|', *rows, ''])
        if len(rows) < 4:
            sections.extend(['本时段可核实时间的中文选题不足四条，更多报道见完整版。', ''])
    lines = [f'# 📰 {day} 每日双报', '', f'本期两版均采集于北京时间 {am["at"]}。', '']
    topics = [cat for cat in PRIORITY if cat in leads][:3]
    if topics:
        lines.extend(['**今日重点**　' + '　·　'.join(leads[c][0] for c in topics[:2]), ''])
    lines.extend(sections)
    points = []
    for cat in topics:
        title, impact = leads[cat]
        note = analysis(model, title, follow=True)
        if note and score(note, impact) < 0.6:
            points.append(f'- **{cat}**　{note}')
    if points:
        lines.extend(['## 🎯 重点跟踪（AI 分析）', '', *points, ''])
    if not model.calls or not leads:
        lines.extend(['本期模型解读不完整，已保留可用的报道和链接。', ''])
    lines.extend(['分析仅供参考，新闻以原文为准。', '',
                  f'[完整早报]({BASE}{am["key"]}.html) · [昨晚回顾]({BASE}{pm["key"]}.html) · [历史归档]({BASE}archive.html)', ''])
    return '\n'.join(lines)


if __name__ == '__main__':
    am, pm = pair(Path('history/editions'))
    model = Model()
    # Leave time for validation and Pages even when the earlier translation step runs long.
    model.end = time.monotonic() + 480
    path = Path('output/site') / (am['at'][:10] + '-digest.md')
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(build(am, pm, model), encoding='utf-8')
    print('Digest:', path, 'model calls:', model.calls, 'errors:', model.errors)
