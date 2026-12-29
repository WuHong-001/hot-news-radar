from html import escape as e
from pathlib import Path
import json
import re
from .collect import safe

def layout(title,body):
    css=Path('brief/theme.css').read_text('utf-8')
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{e(title)} · 热点雷达</title><style>{css}</style>
<body id="top"><header><a href="index.html" class="logo"><i></i> 热点雷达</a>
<div><a href="index.html">最新一期</a><a href="archive.html">历史简报</a></div></header>
<main>{body}</main><footer>计划每天北京时间 08:00 生成双报，实际发布时间可能延后 · AI 译文及分析仅供参考，请核对原文。<a href="#top">回到顶部 ↑</a></footer></body></html>"""

def link(title,url):
    return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(title)} ↗</a>' if safe(url) else e(title)

def card(g,i):
    items=''
    for k,r in enumerate(g['items']):
        headline=r.get('zh') or r['title']
        title=link(headline,r['url'])
        if r.get('zh'):
            title+=f'<small lang="en">{e(r["title"])}</small>'
        meta=e(r['source'])+'　'+(e(r['time'][5:]) if r['time'] else '采集时在榜')
        for name,url in (r.get('also',[])+r.get('related',[]))[:3]:
            meta+=' · '+link(name,url)
        items+=f'<article><div>{title}</div><small>{meta}</small></article>'
        if k==0 and g['impact']:
            items+=f'<aside><b>AI 解读</b> {e(g["impact"])}</aside>'
    return f'<section id="c{i}"><h2><em>0{i+1}</em> {e(g["cat"])}<small>{g["total"]} 条入库</small></h2>{items or "本期无近期有效报道"}</section>'

def page(d):
    groups=d['groups']
    info=d['stats']
    nav=''.join(f'<a href="#c{i}">{e(g["cat"])}</a>' for i,g in enumerate(groups))
    h=d['health']
    online=sum(bool(x[0]) for x in h.values())
    status=''.join(f'<li>{e(n)}　{v[0] or e(v[1])}</li>' for n,v in h.items())
    day=d['key'][:10]
    label=day[5:].replace('-','月')+'日 · '+('早报' if d['edition']=='早报' else '晚报回顾')
    alert='' if info['analyzed']==sum(bool(g['items']) for g in groups) and info['translated']==info['foreign'] else '<p>部分解读或翻译暂不可用，已保留原文。</p>'
    if d.get('reviewed'):
        alert+='<p>本期机器译文与解读已复核编辑，新闻事实以原文为准。</p>'
    body=f"""<div class="date">{d.get('period',day)}　·　北京时间</div><h1>{label}</h1>
    <p>{online} / {len(h)} 个来源有更新　·　采集 {info['input']:,} 条　·　去重后 {info['unique']:,} 条　·　精选 {sum(len(g['items']) for g in groups)} 条</p>{alert}
    <div class="pair">{d.get('siblings','')}</div><nav>{nav}</nav><div class="grid">{''.join(card(g,i) for i,g in enumerate(groups))}</div>
    <details><summary>查看本轮来源与分时筛选前的采集量</summary><ul>{status}</ul></details>"""
    return layout(label,body)

def render(folder,site):
    site.mkdir(parents=True,exist_ok=True)
    links=[]
    for file in sorted(folder.glob('*.json'),reverse=True):
        if not re.fullmatch(r'\d{4}-\d\d-\d\d-(am|pm)',file.stem):
            continue
        d=json.loads(file.read_text('utf-8'))
        from datetime import date,timedelta
        am=file.stem.endswith('-am')
        dt=date.fromisoformat(file.stem[:10])
        other=(dt+timedelta(days=-1 if am else 1)).isoformat()+('-pm' if am else '-am')
        if (folder/(other+'.json')).is_file():
            d['siblings']=f'<a href="{other}.html">{"前一晚回顾" if am else "次日早报"}　{other[:10]} →</a>'
        html=page(d)
        if not links:
            (site/'index.html').write_text(html,'utf-8')
        (site/(file.stem+'.html')).write_text(html,'utf-8')
        links.append(f'<a class="past" href="{file.stem}.html">{file.stem[:10]}　{d["edition"]} · {d["at"]} 采集<span>查看 →</span></a>')
    if not links:
        raise RuntimeError('缺少简报')
    (site/'archive.html').write_text(layout('历史简报','<div class="date">按采集时间倒序</div><h1>历史简报</h1>'+''.join(links)),'utf-8')

if __name__=='__main__':
    render(Path('history/editions'),Path('output/site'))
