"""Only this step receives Feishu secrets. Never print response bodies or URLs."""
import base64
import hmac
import json
import os
import re
import time
from pathlib import Path
import urllib.request
import urllib.parse

def payload(report,base,secret=''):
    parts=[f"热点雷达 · {report['at']} {report['edition']}"]
    for g in report['groups']:
        if g['items']:
            top=g['items'][0]
            title=top.get('zh') or top['title']
            parts.append('【'+g['cat']+'】'+title[:92])
    parts.append('简报与原文 '+base.rstrip('/')+'/'+report['key']+'.html')
    body=dict(msg_type='text',content=dict(text='\n\n'.join(parts)))
    if secret:
        ts=str(int(time.time()))
        key=(ts+'\n'+secret).encode()
        body.update(timestamp=ts,sign=base64.b64encode(hmac.digest(key,b'','sha256')).decode())
    return body

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

if __name__=='__main__':
    url=os.getenv('FEISHU_WEBHOOK_URL','').strip()
    d=json.loads(Path('output/current.json').read_text('utf-8'))
    body=payload(d,os.environ['SITE_URL'],os.getenv('FEISHU_SECRET'))
    if not url or os.getenv('SEND')!='true':
        print('飞书仅生成消息，未发送。')
    else:
        if not re.fullmatch(r'https://open\.feishu\.cn/open-apis/bot/v2/hook/[a-zA-Z0-9_-]+',url):
            raise SystemExit('飞书地址格式不正确')
        try:
            req=urllib.request.Request(url,json.dumps(body).encode(),{'Content-Type':'application/json'})
            with urllib.request.build_opener(NoRedirect).open(req,timeout=20) as r:
                resp=json.load(r)
            if resp.get('code',resp.get('StatusCode'))!=0:
                raise ValueError()
        except Exception:
            raise SystemExit('飞书未确认成功，请检查机器人权限、签名和关键词') from None
        print('飞书确认成功')
