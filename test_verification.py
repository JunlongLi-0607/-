import copy
import unittest
from server import Session, META
from verification import verify

class VerificationChecks(unittest.TestCase):
    def setUp(self):
        self.s=Session('中国2019—2023年总人口趋势')
        self.q=self.s.tool('run_sql',{'sql':'SELECT year, population FROM population ORDER BY year'})
        self.args={'query_id':self.q['query_id'],'chart_type':'line','display_unit':'亿人','divisor':100000000,'indicator':META['indicator']}
        self.c=self.s.tool('render_chart',self.args)['chart']
    def tearDown(self):self.s.db.close()
    def check(self,c=None,prompt='中国2019—2023年总人口趋势',meta=None):
        return verify(c or self.c,self.q,prompt,META if meta is None else meta)
    def test_matching_and_conversion(self):
        v=self.c['verification']
        self.assertEqual(v['indicator']['status'],'match')
        self.assertEqual(v['unit']['status'],'correct')
        self.assertEqual(self.c['rows'][0]['display'],14.07745)
    def test_original_unit(self):
        c=self.s.tool('render_chart',{**self.args,'display_unit':'人','divisor':1})['chart']
        self.assertEqual(c['verification']['unit']['status'],'correct')
        self.assertEqual(c['rows'][0]['display'],c['rows'][0]['population'])
    def test_growth_and_ambiguity(self):
        self.assertEqual(self.check(prompt='中国人口增长率')['indicator']['status'],'mismatch')
        self.assertEqual(self.check(prompt='中国人口趋势')['indicator']['status'],'confirm')
        self.assertEqual(self.check(prompt='中国户籍总人口')['indicator']['status'],'confirm')
    def test_bad_formula_values_axis(self):
        for field,value in [('divisor',10000),('axis_unit','万人')]:
            c=copy.deepcopy(self.c);c[field]=value
            self.assertEqual(self.check(c)['unit']['status'],'inconsistent')
        c=copy.deepcopy(self.c);c['rows'][0]['display']=999
        self.assertEqual(self.check(c)['unit']['status'],'inconsistent')
        c=copy.deepcopy(self.c);c['options']={'yAxis':{'name':'人口（万人）'}}
        self.assertEqual(self.check(c)['unit']['status'],'inconsistent')
    def test_missing_and_binding(self):
        self.assertEqual(self.check(meta={})['indicator']['status'],'unknown')
        self.assertEqual(self.check(meta={})['unit']['status'],'unknown')
        c=copy.deepcopy(self.c);c['indicator']='wrong'
        self.assertEqual(self.check(c)['indicator']['status'],'mismatch')
    def test_runtime_rejects_bad_conversion(self):
        self.assertIn('error',self.s.tool('render_chart',{**self.args,'divisor':1000}))

if __name__=='__main__':unittest.main()
