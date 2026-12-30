"""Generate local draft PDF statements. Requires reportlab."""
import io,zipfile,sys
from reportlab.pdfgen.canvas import Canvas
from engine import *
def statement(row,employee,company):
    b=io.BytesIO();c=Canvas(b,pagesize=(595,842),invariant=1)
    dark='#143248';green='#00766C';grey='#536B7A'
    def box(y,h,color):
        c.setFillColor(color);c.roundRect(38,842-y-h,519,h,8,fill=1,stroke=0)
    def label(x,y,s,size=11,color=dark,bold=False,right=False):
        c.setFillColor(color);c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
        (c.drawRightString if right else c.drawString)(x,842-y,s)
    def amt(k):return f"{Decimal(row[k])/100:,.2f}"
    box(32,110,dark)
    label(56,60,'PAYCORE NG    /    PAY STATEMENT',10,'#99E2D6',True)
    label(538,60,row['period'][:7],11,'white',True,True)
    def fit(text,font,preferred,available):
        return min(preferred,available / max(c.stringWidth(text,font,1),1))
    name=employee['full_name']
    label(56,96,name,fit(name,'Helvetica-Bold',23,480),'white',True)
    summary=company+'    /    '+row['emp']+'    /    '+employee['department']
    label(56,121,summary,fit(summary,'Helvetica',11,389),'white')
    label(538,121,row['paid_days']+' paid days',11,'white',False,True)
    box(158,60,'#DDF3EF');label(55,195,'Estimated net pay',14,green,True)
    label(538,196,'NGN '+amt('net'),21,green,True,True)
    y=245
    for title,items in [('EARNINGS',[('Basic salary','basic'),('Housing','housing'),('Transport','transport'),('Other allowance','extra'),('Bonus','bonus'),('Commission','commission'),('Overtime','overtime'),('Arrears','arrears'),('Gross pay','gross')]),('EMPLOYEE DEDUCTIONS',[('Pension','pension'),('National Housing Fund','nhf'),('Estimated PAYE','paye'),('Loan or advance recovery','recovery')]),('EMPLOYER COSTS  /  EXCLUDED FROM DEDUCTIONS',[('Employer pension','employer_pension'),('NSITF','nsitf'),('ITF accrual','itf_accrual'),('Total cost including gross pay','cost')])]:
        label(55,y,title,10,green,True);label(538,y,'NGN',10,green,True,True);y+=21
        for name,k in items:
            if not int(row[k]) and k in ['commission','bonus','overtime','arrears']:continue
            bold=k in ['gross','cost']
            if bold:box(y-14,20,'#EDF3F6')
            label(55,y,name,11,dark,bold);label(538,y,amt(k),11,dark,bold,True);y+=21
        y+=14
    if int(row['refund_review']):label(55,722,'Review possible excess withholding of NGN '+amt('refund_review')+'. No refund issued.',10,'#A34F17',True)
    label(55,760,'DRAFT   /   SYNTHETIC DATA   /   FOR DEMONSTRATION ONLY',10,green,True)
    label(55,780,'Run '+row['run']+'    |    Year-to-date projection. No payment authorised.',10,grey)
    c.save();return b.getvalue()
if __name__=='__main__':
    period=sys.argv[1] if len(sys.argv)>1 else '2026-12'
    t=load();people={r['emp']:r for r in t['employees']}
    with sqlite3.connect(ROOT/'source/data/paycore.sqlite') as db:companies=dict(db.execute('select company,name from companies'))
    with (OUT/'register.csv').open() as f:rows=[r for r in csv.DictReader(f) if r['period'][:7]==period]
    if not rows:sys.exit('Use YYYY-MM within 2025 or 2026')
    with zipfile.ZipFile(OUT/('payslips-'+period+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for r in rows:
            z.writestr(r['emp']+'.pdf',statement(r,people[r['emp']],companies[r['company']]))
    print(len(rows),'PDFs')
