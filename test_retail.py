import unittest
from retail import RetailSession, METRICS, POLICY, MANIFEST

class RetailChecks(unittest.TestCase):
    def setUp(self):self.s=RetailSession('2011年每月销售额')
    def tearDown(self):self.s.db.close()
    def query(self,metric='sales',expr=None):
        return self.s.tool('run_sql',{'sql':f"SELECT substr(invoice_date,1,7) AS period, {expr or METRICS[metric]['expression']} AS value FROM transactions WHERE {POLICY} AND date(invoice_date) BETWEEN '2011-01-01' AND '2011-12-31' GROUP BY substr(invoice_date,1,7) ORDER BY period",'metric':metric,'group_by':'month','start_date':'2011-01-01','end_date':'2011-12-31','country':''})
    def test_source_and_all_metrics(self):
        self.assertEqual(MANIFEST['rows'],541909)
        for metric in METRICS:
            q=self.query(metric);self.assertNotIn('error',q)
            m=METRICS[metric]
            c=self.s.tool('render_chart',{'query_id':q['query_id'],'indicator':metric,'chart_type':'bar','display_unit':m['original_unit'],'divisor':1,'options':{}})
            self.assertNotIn('error',c);self.assertEqual(c['chart']['verification']['unit']['status'],'correct')
    def test_wrong_order_formula_and_write(self):
        self.assertIn('error',self.query('orders','COUNT(*)'))
        self.assertIn('error',self.s.tool('run_sql',{'sql':'DELETE FROM transactions','metric':'sales','group_by':'month','start_date':'2011-01-01','end_date':'2011-12-31','country':''}))
    def test_conversion_and_indicator(self):
        q=self.query();args={'query_id':q['query_id'],'indicator':'sales','chart_type':'line','display_unit':'万英镑','divisor':10000,'options':{}}
        c=self.s.tool('render_chart',args)['chart']
        self.assertEqual(c['rows'][0]['display'],c['rows'][0]['value']/10000)
        self.assertEqual(c['verification']['indicator']['status'],'match')
        self.assertIn('error',self.s.tool('render_chart',{**args,'indicator':'orders'}))
        self.assertIn('error',self.s.tool('render_chart',{**args,'divisor':100}))

if __name__=='__main__':unittest.main()
