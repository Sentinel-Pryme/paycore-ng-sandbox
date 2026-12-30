from pathlib import Path
import sqlite3,os
os.chdir(Path(__file__).resolve().parent)
db=sqlite3.connect('file:data/paycore.sqlite?mode=ro',uri=True)
def money(k):return f'₦{k/100:,.2f}'
def table(head,rows):
 return '<table><thead><tr>'+''.join('<th>'+h+'</th>' for h in head.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'
a=list(db.execute('select period,sum(paid_staff),sum(gross),sum(net),sum(cost) from monthly group by period order by period'))
m,n,g,t,c=a[-1];delta=db.execute('select sum(net_delta) from exceptions').fetchone()[0]
s="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>PayCore NG | Reconciliation</title>
<style>body{font:16px/1.55 system-ui;color:#16384a;background:#f2f6f7;margin:0}main{max-width:940px;margin:auto;padding:4%}header,section{padding:24px;border-radius:12px;background:white;margin-bottom:16px;overflow:auto}header{background:#10384a;color:white}small{letter-spacing:1px}h1,h2{line-height:1.2;margin:12px 0}b{color:#ac421e}table{width:100%;border-collapse:collapse;white-space:nowrap;font-size:14px;text-align:right;font-variant-numeric:tabular-nums}td,th{padding:7px;border-bottom:1px solid #d9e4e6}td:first-child,th:first-child{text-align:left}th{color:#007369}summary{cursor:pointer;font-weight:bold}i{display:block;background:#118d85;height:10px}@media print{body{background:white}header{color:black}section{overflow:visible}table{font-size:10px}}</style>
<main><header><small>PAYCORE NG　 /　 PHASE 02　 /　 SYNTHETIC DATA</small><h1>December 2026 payroll review</h1>Oluwadolapo Oginni　·　Five-employer simulation</header>"""
s+=f'<section><h2>Hold the payment file</h2>The staged total of {money(t+delta)} exceeds approved net pay of {money(t)} by <b>{money(delta)}</b>. Remove repeated payments, restore approved amounts and resolve missing bank tokens before generating a replacement file.'
s+=table('Exception|Rows|Net overstatement',[(i,k,money(x)) for i,k,x in db.execute('select issue,count(*),sum(net_delta) from exceptions group by issue order by 3 desc')])
s+='<p>Gross discrepancies and missing tokens leave the net total unchanged. An amount-only check would miss them.</p><details><summary>Inspect flagged rows</summary>'+table('Row|Run|Employee|Issue|Net effect',[(i,r,e,k,money(v)) for i,r,e,k,v in db.execute('select * from exceptions order by 1')])+'</details></section>'
s+=f'<section><h2>Who received pay?</h2>{n} people earned December pay, including six who left during the month. The closing roster contains 481 active staff.'
s+=table('Employer|Paid|Gross|Net|Modelled cost',[(name,k,money(g1),money(t1),money(c1)) for name,k,g1,t1,c1 in db.execute("select name,paid_staff,gross,net,cost from monthly join companies using(company) where period='2026-12-01' order by 3 desc")]+[['Total',n,money(g),money(t),money(c)]])
s+='<p>Follow up on the ₦78,000 loan balance for former employee AP138. Check the final settlement and recovery agreement before recording any further payment.</p></section>'
peak=max(r[2] for r in a)
s+='<section><h2>Monthly gross payroll</h2>Each bar shows gross pay relative to the highest month. The simulation includes December bonuses.'+table('Month|People paid|Gross pay|Share of peak|Net pay',[(d[:7],n,money(g),f'<i style="width:{100*g/peak:.1f}%"></i>',money(t)) for d,n,g,t,c in a])+'</section>Illustrative payroll estimates only. No bank transfers or live remittances. See README.md for assumptions.</main></html>'
Path('PayCoreNG_Review.html').write_text(s,encoding='utf-8')
