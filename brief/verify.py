from pathlib import Path
import json
from .collect import CATS, safe
from .push import payload

d=json.loads(Path('output/current.json').read_text('utf-8'))
s=d['stats']
site=Path('output/site')
html=(site/(d['key']+'.html')).read_text('utf-8')
assert (site/'index.html').exists()
assert d['key']+'.html' in (site/'archive.html').read_text('utf-8')
assert s['unique']>0 and len(d['groups'])==len(CATS)
assert all(g['cat'] in html for g in d['groups'])
assert all(safe(r['url']) for g in d['groups'] for r in g['items'])
assert '简报与原文' in payload(d,'https://example.org/')['content']['text']
print(s)
if not s['analyzed'] or not s['calls'] or (s['foreign'] and not s['translated']):
    print('::warning::AI 结果不完整，请检查推理日志。')
