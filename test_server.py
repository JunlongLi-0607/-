import unittest
from server import Session, run

class Checks(unittest.TestCase):
    def test_personalized_chart_and_rejections(self):
        s=Session()
        try:
            q=s.tool('run_sql',{'sql':'SELECT year, population FROM population'})
            args={'query_id':q['query_id'],'chart_type':'line','display_unit':'亿人','divisor':100000000}
            options={'yAxis':{'min':13,'max':15},'title':{'text':'我的人口趋势'},'color':['#ff8800'],'series':[{'smooth':True,'lineStyle':{'type':'dashed'},'label':{'show':True}}]}
            result=s.tool('render_chart',{**args,'options':options})
            self.assertEqual(result['chart']['options'],options)
            for bad in [{'yAxis':{'min':15,'max':13}},{'yAxis':{'max':14}},{'series':[{'data':[99]}]},{'dataset':{}},{'title':{'text':'<script>'}}]:
                self.assertIn('error',s.tool('render_chart',{**args,'options':bad}))
        finally:s.db.close()
    def test_demo_and_correction(self):
        d=run('', 'demo', True)
        self.assertNotIn('error',d)
        self.assertIn('error',d['events'][2]['result'])
        self.assertEqual(d['chart']['rows'][0]['display'],d['chart']['rows'][0]['value']/10000)
    def test_sql_and_data_integrity(self):
        s=Session()
        try:
            for sql in ['DELETE FROM population', 'SELECT year, population/10 AS population FROM population', 'SELECT year, population FROM population UNION ALL SELECT year, population FROM population']:
                self.assertIn('error',s.tool('run_sql',{'sql':sql}))
            self.assertEqual(len(s.tool('run_sql',{'sql':'SELECT year, population FROM population'})['rows']),5)
        finally:s.db.close()

if __name__=='__main__':unittest.main()
