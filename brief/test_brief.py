"""Offline regression tests for the two Beijing-time windows and publication safety."""
import unittest
from .collect import safe, unique
from .edition import window
from .render import link

def sample(stamp):
    return {'time':stamp,'url':'https://example.org/story','title':'测试新闻','source':'样例'}

class BriefTests(unittest.TestCase):
    def test_day_boundary(self):
        times=['2026-12-31 17:59','2026-12-31 18:00','2026-12-31 23:59',
               '2027-01-01 00:00','2027-01-01 09:30','2027-01-01 09:31','']
        d={'at':'2027-01-01T01:30:55+00:00','rows':[sample(t) for t in times]}
        pm,_,_,yesterday=window(d,False)
        am,_,_,today=window(d,True)
        self.assertEqual(pm,'2026-12-31-pm')
        self.assertEqual(am,'2027-01-01-am')
        self.assertEqual([r['time'] for r in yesterday],times[1:3])
        self.assertEqual([r['time'] for r in today],times[3:5]+[''])

    def test_dedup(self):
        a=sample('')
        rows=unique([a,dict(a),dict(a,url='https://other.example.com',title='测试 新闻！')])
        self.assertEqual(len(rows),1)
        self.assertEqual(len(rows[0]['also']),1)

    def test_external_content(self):
        for url in ['javascript:alert(1)','data:text/html,bad','https://x@evil.example','file:///root']:
            self.assertFalse(safe(url))
        self.assertNotIn('<script>',link('<script>alert(1)</script>','https://example.org/'))
        self.assertNotIn('href=',link('bad','javascript:evil'))
