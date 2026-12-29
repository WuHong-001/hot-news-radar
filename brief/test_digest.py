import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from .digest import analysis, build, pair


def doc(am):
    day, hour = ('2027-01-01', '08:12') if am else ('2026-12-31', '19:01')
    return dict(key=day+('-am' if am else '-pm'), at='2027-01-01 08:12',
                period=day+(' 00:00 – 08:12' if am else ' 18:00 – 23:59'),
                groups=[dict(cat='跨境电商', impact='这一条只属于第一条新闻的分析。',
                             items=[dict(title=title, url='https://example.org/'+day+str(i), time=day+' '+hour)
                                    for i, title in enumerate(['节前多地加开货运班列', '新开跨境物流服务站点'] if am else ['海关推出出口申报新服务'])])])


class DigestTest(unittest.TestCase):
    def test_impact(self):
        model = Mock()
        title = '出口企业物流成本可能上涨'
        model.ask.return_value = title + '，值得关注。'
        self.assertFalse(analysis(model, title, '跨境电商'))
        model.ask.return_value = '低价直邮卖家可能面临更大的利润压力。'
        self.assertEqual(analysis(model, title, '跨境电商'), model.ask.return_value)

    def test_pair(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            a, b = doc(True), doc(False)
            for d in [a, b]:
                (root/(d['key']+'.json')).write_text(json.dumps(d))
            self.assertEqual(pair(root), (a, b))
            b['at'] = '2026-12-31 08:12'
            (root/(b['key']+'.json')).write_text(json.dumps(b))
            with self.assertRaises(ValueError):
                pair(root)

    def test_selection_and_fallback(self):
        model = Mock(calls=0)
        model.ask.return_value = '2'
        text = build(doc(True), doc(False), model)
        self.assertIn('新开跨境物流服务站点', text)
        self.assertNotIn('第一条新闻', text.split('昨晚回顾')[0])
        self.assertIn('2026-12-31-pm.html', text)
        self.assertIn('2027-01-01-am.html', text)

    def test_exclude_invalid(self):
        model = Mock(calls=2)
        model.ask.return_value = '无依据保证收益1000倍的说法'
        a, b = doc(True), doc(False)
        a['groups'][0]['items'][0]['time'] = '2027-01-01 08:13'
        a['groups'][0]['items'][1]['url'] = 'javascript:alert(1)'
        b['groups'][0]['items'][0]['title'] = '新闻测试|[点此](https://example.org/)'
        text = build(a, b, model)
        self.assertNotIn('货运班列', text)
        self.assertNotIn('javascript:', text)
        self.assertNotIn('点此', text)
        self.assertNotIn('1000倍', text)
