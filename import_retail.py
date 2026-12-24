"""Import the original UCI workbook without third-party dependencies."""
import sqlite3, zipfile, json, hashlib
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timedelta
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parent
def build(archive):
    data=ROOT/'data';data.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        workbook=data/'Online Retail.xlsx'
        workbook.write_bytes(z.read(next(n for n in z.namelist() if n.endswith('.xlsx'))))
    ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    with zipfile.ZipFile(workbook) as z:
        strings=[]
        with z.open('xl/sharedStrings.xml') as f:
            for _,e in ET.iterparse(f,events=('end',)):
                if e.tag==ns+'si':
                    strings.append(''.join(t.text or '' for t in e.iter(ns+'t')));e.clear()
        db=sqlite3.connect(data/'retail.sqlite')
        db.execute('DROP TABLE IF EXISTS transactions')
        db.execute('CREATE TABLE transactions(row_id INTEGER PRIMARY KEY, invoice_no TEXT, stock_code TEXT, description TEXT, quantity INTEGER, invoice_date TEXT, unit_price_milli INTEGER, customer_id TEXT, country TEXT)')
        batch=[];count=0
        with z.open('xl/worksheets/sheet1.xml') as f:
            for _,e in ET.iterparse(f,events=('end',)):
                if e.tag!=ns+'row':continue
                if e.get('r')=='1':e.clear();continue
                values={}
                for cell in e.findall(ns+'c'):
                    v=cell.find(ns+'v');value=v.text if v is not None else None
                    if cell.get('t')=='s' and value is not None:value=strings[int(value)]
                    values[''.join(c for c in cell.get('r') if c.isalpha())]=value
                price=Decimal(values['F'])
                if abs(price*1000 - (price*1000).to_integral_value()) > Decimal('0.000001'):raise ValueError('价格精度超过千分之一英镑')
                date=datetime(1899,12,30)+timedelta(days=float(values['E']))
                batch.append((int(e.get('r'))-1,values['A'],values['B'],values.get('C'),int(values['D']),date.isoformat(timespec='seconds'),int((price*1000).to_integral_value()),values.get('G'),values['H']))
                count+=1;e.clear()
                if len(batch)>=5000:db.executemany('INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?)',batch);batch=[]
        db.executemany('INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?)',batch)
        db.execute('CREATE INDEX retail_date ON transactions(invoice_date)')
        db.commit()
        extent=db.execute('SELECT min(invoice_date),max(invoice_date),count(distinct country) FROM transactions').fetchone()
        manifest={'source':'https://archive.ics.uci.edu/dataset/352/online+retail','download':'https://archive.ics.uci.edu/static/public/352/online+retail.zip','rows':count,'date_min':extent[0],'date_max':extent[1],'countries':extent[2],'sha256':hashlib.sha256(workbook.read_bytes()).hexdigest(),'price_storage':'整数千分之一英镑，原始价格乘1000，消除Excel浮点尾差；超过0.000001千分英镑的精度差异会拒绝导入','filters':'原始记录完整保留，包括取消、负数量、零价格及缺失客户ID'}
        (data/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8');db.close();print(json.dumps(manifest,ensure_ascii=False))
if __name__=='__main__':
    import sys
    build(sys.argv[1])
