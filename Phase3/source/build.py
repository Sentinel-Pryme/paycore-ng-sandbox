"""Synthetic historical fixtures. Money in kobo. No external dependencies."""
import calendar,csv,sqlite3,random,datetime as dt
from pathlib import Path
from decimal import Decimal as D,ROUND_HALF_UP
from collections import defaultdict
from itertools import accumulate
import os
os.chdir(Path(__file__).resolve().parent)
sqlite3.register_adapter(dt.date,lambda d:d.isoformat())
rng=random.Random(2612)
out=Path('data');out.mkdir(exist_ok=True)
db=sqlite3.connect(':memory:')
db.executescript('PRAGMA foreign_keys=ON;'+Path('schema.sql').read_text())
def add(t,*v):
 db.execute('INSERT INTO '+t+' VALUES('+','.join('?'*len(v))+')',v)
def rnd(n,d=1):return int((D(n)/d).quantize(D(1),rounding=ROUND_HALF_UP))
def estimate(base,year):
 # Constant-month annualisation for mock historical records only
 if year==2025:
  base-=max(20000000,rnd(base,100))+rnd(base,5)
  bands=[(300000,7),(300000,11),(500000,15),(500000,19),(1600000,21),(10**9,24)]
 else:bands=[(800000,0),(2200000,15),(9000000,18),(13000000,21),(25000000,23),(10**9,25)]
 a=0
 for width,rate in bands:
  part=max(0,min(base,width*100));a+=part*rate;base-=part
 return rnd(a,1200)
months=[dt.date(y,m,1) for y in [2025,2026] for m in range(1,13)]
for code in ['basic','housing','transport','extra','bonus','commission','overtime','arrears','unpaid_days']:
 add('components',code,int(code!='unpaid_days'),int(code in ['basic','housing','transport','extra']))
for y in (2025,2026):
 for k,bp,basis in [('pension',800,'recurring'),('employer_pension',1000,'recurring'),('NHF',250,'elected gross'),('NSITF',100,'gross'),('ITF',100,'gross accrual'),('PAYE',None,'estimate '+str(y))]:
  add('rules',k+str(y),'NG',f'{y}-01-01',f'{y}-12-31',bp,basis,'simulation')
first='Bisi Kemi Tunde Ife Amaka Emeka Nneka Chidi Musa Amina Zainab Hauwa Femi Wale Ngozi Sola Tobi Ada Fola Efe Ayo Tola Fatima Uche Kunle'.split()
last='Lawal Bello Obi Okafor Adeyemi Ogundipe Abubakar Ahmed Etim Bassey Nwosu Aliyu Usman Adeoye Eze Musa Hassan Ibrahim Adebayo Ojo Okoro Danjuma Udo Chukwu Yusuf'.split()
names=[a+' '+b for a in first for b in last if a!=b and a+' '+b!='Bisi Lawal'];rng.shuffle(names)
for company,name,count in [('AH','Apex Holdings',50),('AP','ApexPay',160),('AS','Apex Systems',130),('HR','ApexHR',90),('AD','Apex Digital',70)]:
 add('companies',company,name,count)
 for m in months:
  run=company+str(m)[:7]
  add('runs',run,company,m,'regular',1,'SN-'+run,'locked',None)
  for step,action in enumerate(['Prepared','Reviewed','Approved','Locked'],1):
   add('decisions',run,step,company+'-actor'+str(step),action,str(m.replace(day=24+step))+'T16:00:00+01:00','Synthetic close')
 for i in range(1,count+1):
  staff=f'{i:03}';e=company+staff;grade=rng.randint(1,6)
  hire=dt.date(2023,1,1) if i%5 else rng.choice(months[:20]).replace(day=rng.randint(2,16))
  end=rng.choice(months[20:]).replace(day=rng.randint(15,27)) if i%23==0 else None
  if e=='HR005':hire=dt.date(2026,4,16)
  add('employees',e,company,staff,'Bisi Lawal' if e=='AH001' else names.pop(),rng.choice(['Lagos','FCT','Oyo','Ogun','Rivers','Kano']),rng.choice(['Engineering','Sales','Finance','People','Operations']),grade,'DEMO-'+e,'Exited' if end else 'Active')
  add('contracts',e,'Fixed term' if end else 'Permanent',hire,end)
  for y in [2025,2026]:add('openings',e,y,0,0)
  for scheme,on in [('pension',1),('NHF',int(i%4==0))]:add('elections',e,scheme,hire,end,on,'SIM-'+e+scheme,'HR-'+company)
  amount={'AH001':450000,'HR005':300000}.get(e,[250000,360000,500000,750000,1100000,1700000][grade-1]+rng.randrange(0,10)*5000)*100
  revision=months[18] if i%3==0 and hire<months[15] else None
  pct=[50,25,15,10] if grade<5 else [45,20,15,20]
  for j,start in enumerate([hire]+([revision] if revision else [])):
   pay=amount if not j else rnd(amount*112,100)
   add('terms',e,start,revision-dt.timedelta(days=1) if revision and not j else end,'Executive' if grade>=5 else 'Standard',*[pay*x//100 for x in pct],'T'+e+str(j))
  balance=0
  if i%6==0 or i%11==0:
   balance=amount//2;due=max(months[14],next(m for m in months if m>=hire));inst=rnd(balance,10 if i%6==0 else 3)
   add('loans','L'+e,e,'Loan' if i%6==0 else 'Advance',due,balance,inst)
  for m in months:
   days=calendar.monthrange(m.year,m.month)[1];lastday=m.replace(day=days)
   if hire>lastday or end and end<m:continue
   run=company+str(m)[:7];events=[]
   if e not in ('AH001','HR005'):
    if m.month==12:events.append(('bonus',1,3500000))
    if company=='AP' and i%2:events.append(('commission',1,rng.randint(1,10)*500000))
    if company=='AD' and i%3:events.append(('overtime',rng.randint(1,12),200000))
    if revision==m:events.append(('arrears',1,1800000))
    if i%13==0 and m.month==5:events.append(('unpaid_days',2,0))
   for code,u,v in events:
    key=run+e+code;add('events',key,e,m,code,u,v,'OK'+key)
   paid=(min(end or lastday,lastday)-max(m,hire)).days+1-sum(u for c,u,v in events if c=='unpaid_days')
   rec=rnd((pay if revision and m>=revision else amount)*paid,days)
   var=sum(u*v for c,u,v in events);g=rec+var;p=rnd(rec*8,100);nh=rnd(g,40) if i%4==0 else 0
   tax=estimate((g-p-nh)*12,m.year);rep=min(balance,inst) if balance and m>=due else 0
   add('payroll',run,company,e,paid,rec,var,g,p,nh,g*12,tax,rep,g-p-nh-tax-rep,rnd(rec,10),rnd(g,100),rnd(g,100))
   if rep:
    balance-=rep;add('recoveries','L'+e,run,e,rep,balance)
for row in db.execute('SELECT run,sum(gross),sum(employer_pension+nsitf+itf_accrual),sum(net),sum(paye),sum(pension),sum(nhf),sum(recovery) FROM payroll GROUP BY run'):
 run,g,c,n,t,p,h,r=row;add('exports','EX-'+run,run,n,1)
 for acc,d,k in [('Salary',g,0),('Employer cost',c,0),('Employer liability',0,c),('Net',0,n),('PAYE',0,t),('Pension',0,p),('NHF',0,h),('Loan receivable',0,r)]:add('journal',run,acc,d,k)
rows=db.execute("SELECT p.run,p.emp,p.gross,p.net,e.bank_token FROM payroll p JOIN employees e USING(emp) JOIN runs r ON r.run=p.run WHERE r.period='2026-12-01' ORDER BY p.emp").fetchall()
for ix,(run,e,g,n,token) in enumerate(rows+rows[:5],1):
 add('staging',ix,run,e,g+1000000*(6<=ix<=10),n+500000*(11<=ix<=15),None if 16<=ix<=20 else token)
db.commit()
tmp=out/'temp.db'
with sqlite3.connect(tmp) as dest:db.backup(dest)
dest.close();tmp.replace(out/'paycore.sqlite')
with open('postgres.sql','w') as f:
 print('BEGIN;',Path('schema.sql').read_text(),sep='\n',file=f)
 for t,kind in db.execute("SELECT name,type FROM sqlite_master WHERE type IN ('table','view') ORDER BY rowid"):
  cur=db.execute('SELECT * FROM '+t+' ORDER BY 1,2,3')
  with open(out/(t+'.csv'),'w',encoding='utf8',newline='') as z:
   w=csv.writer(z);w.writerow([a[0] for a in cur.description]);w.writerows(cur)
  if kind=='table':print(f"\\copy {t} FROM 'data/{t}.csv' WITH (FORMAT csv, HEADER true)",file=f)
 print('COMMIT;',file=f)
