import sqlite3, json, re, math
from pathlib import Path

ROOT=Path(__file__).resolve().parent
POLICY="invoice_no NOT LIKE 'C%' AND quantity > 0 AND unit_price_milli > 0"
METRICS={
 'sales':{'name':'销售金额','expression':'SUM(quantity * unit_price_milli) / 1000.0','original_unit':'英镑','units':{'英镑':1,'千英镑':1000,'万英镑':10000,'百万英镑':1000000},'definition':'符合正向销售口径的明细金额求和：数量 × 原始单价；不是会计净收入，未扣除退货。','aliases':['销售额','销售金额','营业额','sales','revenue']},
 'orders':{'name':'订单数','expression':'COUNT(DISTINCT invoice_no)','original_unit':'单','units':{'单':1,'万单':10000},'definition':'符合正向销售口径的订单号去重计数，不是明细行数。','aliases':['订单数','订单量','orders']},
 'quantity':{'name':'销量','expression':'SUM(quantity)','original_unit':'件','units':{'件':1,'万件':10000},'definition':'符合正向销售口径的商品数量求和，不扣除退货；包含数据中非实物收费项目的可能性，需结合商品进一步确认。','aliases':['销量','销售数量','quantity']},
 'aov':{'name':'客单价','expression':'SUM(quantity * unit_price_milli) / 1000.0 / COUNT(DISTINCT invoice_no)','original_unit':'英镑/单','units':{'英镑/单':1},'definition':'同一分组、同一正向销售范围的销售金额除以去重订单数。','aliases':['客单价','平均订单金额','average order value']}}
MANIFEST=json.loads((ROOT/'data/manifest.json').read_text(encoding='utf-8')) if (ROOT/'data/manifest.json').exists() else {}
def metadata(metric,country):
    m=METRICS[metric]
    return {**m,'indicator':metric,'original_name':m['name']+' (derived from Quantity, UnitPrice, InvoiceNo)','provider':'UCI Machine Learning Repository','dataset':'Online Retail','geography':country or '全部国家/地区','value_field':'value','metadata':MANIFEST.get('source'),'source':MANIFEST.get('source'),'original_definition':m['definition'],'unit_provenance':'UCI 字段说明：UnitPrice 为英镑单价，Quantity 为数量，InvoiceNo 为订单号。派生指标公式由本项目明确定义。','policy':POLICY,'date_min':MANIFEST.get('date_min'),'date_max':MANIFEST.get('date_max')}

class RetailSession:
    def __init__(self,prompt=''):
        self.prompt=prompt;self.events=[];self.queries={};self.chart=None
        self.db=sqlite3.connect((ROOT/'data/retail.sqlite').as_uri()+'?mode=ro',uri=True)
        self.db.execute('PRAGMA query_only=ON')
    def tool(self,name,args):
        try:
            if name=='get_dataset_schema':
                result={'table':'transactions','columns':{'invoice_no':'订单号，C开头为取消','quantity':'商品数量，可为负数','unit_price_milli':'原始英镑单价×1000，整数精确存储','invoice_date':'ISO日期时间','country':'国家英文名','stock_code':'商品编码','customer_id':'客户ID，可缺失'},'metrics':METRICS,'policy':POLICY,'coverage':MANIFEST,'query_contract':'只支持一个指标；SELECT 分组表达式 AS period, 指标表达式 AS value FROM transactions WHERE 正向销售条件 AND 日期条件 [AND country=...] GROUP BY 分组表达式 ORDER BY period。月份：substr(invoice_date,1,7)；年份：substr(invoice_date,1,4)；国家：country。传入metric/group_by/start_date/end_date/country用于独立复算。日期结束日包含在内。'}
            elif name=='run_sql':
                metric=args['metric'];m=METRICS[metric];group=args['group_by'];expr={'month':'substr(invoice_date,1,7)','year':'substr(invoice_date,1,4)','country':'country'}[group]
                start=args['start_date'];end=args['end_date'];country=args.get('country') or ''
                from datetime import date
                if date.fromisoformat(start)>date.fromisoformat(end):raise ValueError('起止日期颠倒')
                sql=args['sql']
                if not sql.strip().lower().startswith('select'):raise ValueError('仅允许只读 SELECT')
                self.db.set_authorizer(None)
                self.db.set_progress_handler(None,0)
                reference=f'SELECT {expr} AS period, {m["expression"]} AS value FROM transactions WHERE {POLICY} AND date(invoice_date) BETWEEN ? AND ?'
                params=[start,end]
                if country:reference+=' AND country = ?';params.append(country)
                reference+=f' GROUP BY {expr} ORDER BY period'
                expected=[dict(zip(('period','value'),r)) for r in self.db.execute(reference,params) if r[1] is not None]
                def auth(action,a,b,c,d):
                    return sqlite3.SQLITE_OK if action in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ) or (action==sqlite3.SQLITE_FUNCTION and b.lower() in ('sum','count','substr','date','strftime','round','like')) else sqlite3.SQLITE_DENY
                self.db.set_authorizer(auth);ticks=[0]
                def progress():ticks[0]+=1;return ticks[0]>100000
                self.db.set_progress_handler(progress,1000)
                cur=self.db.execute(sql)
                if [c[0] for c in cur.description]!=['period','value']:raise ValueError('必须返回 period、value 两列')
                rows=[dict(zip(('period','value'),r)) for r in cur.fetchmany(501)]
                if not rows or len(rows)>500 or len(rows)!=len(expected):raise ValueError('查询结果与声明的指标范围不一致或无有效数据')
                rows.sort(key=lambda r:str(r['period']));expected.sort(key=lambda r:str(r['period']))
                if any(a['period']!=b['period'] or not isinstance(a['value'],(int,float)) or not math.isclose(a['value'],b['value'],rel_tol=1e-10,abs_tol=1e-6) for a,b in zip(rows,expected)):raise ValueError('SQL 结果未通过独立复算：请检查公式、日期、国家、取消与负数过滤条件')
                qid='q_'+str(len(self.queries)+1);result={'query_id':qid,'indicator':metric,'rows':rows,'sql':sql,'metadata':metadata(metric,country),'range':{'start':start,'end':end,'group_by':group,'country':country}};self.queries[qid]=result
            elif name=='render_chart':
                from server import validate_options
                from verification import verify
                q=self.queries[args['query_id']];m=q['metadata'];unit=args['display_unit'];divisor=m['units'].get(unit)
                if divisor is None or divisor!=args['divisor']:raise ValueError('单位换算与指标字典不符：'+str(m['units']))
                if args['indicator']!=q['indicator']:raise ValueError('图表指标与查询指标不一致')
                if args['chart_type'] not in ('line','bar','scatter'):raise ValueError('图表类型不支持')
                rows=[{**r,'display':r['value']/divisor} for r in q['rows']]
                options=validate_options(args.get('options',{}),rows)
                self.chart={**args,'rows':rows,'metadata':m,'options':options,'axis_unit':unit,'range':q['range'],'sql':q['sql']}
                self.chart['verification']=verify(self.chart,q,self.prompt,m)
                result={'success':True,'chart':self.chart}
            else:raise ValueError('未知工具')
        except (ValueError,KeyError,TypeError,sqlite3.Error) as e:result={'error':str(e)}
        self.events.append({'tool':name,'arguments':args,'result':result});return result
