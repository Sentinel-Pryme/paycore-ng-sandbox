"""PayCore NG • simulation only. Monetary operations use integer kobo."""
import calendar, csv, json, sqlite3, argparse
from pathlib import Path
from collections import defaultdict, Counter
from datetime import date
from decimal import Decimal
ROOT=Path(__file__).resolve().parent
CFG=json.loads((ROOT/'policy.json').read_text())
OUT=ROOT/'results'
def div(n,d):
    if n<0:return -div(-n,d)
    return (2*n+d)//(2*d)
def bp(a,r):return div(a*r,10000)
def cash(k):return f'{Decimal(k)/100:.2f}'
def tax(year,base,rent=0):
    """Annual estimate after employee contributions. Ordinary wage-only scenarios."""
    if min(base,rent)<0:raise ValueError('negative base or rent')
    relief=max(20000000,bp(base,100))+bp(base,2000) if year==2025 else min(50000000,bp(rent,2000))
    charge=max(0,base-relief)
    left=charge
    total=0
    for width,rate in CFG[str(year)]:
        part=left if width is None else min(left,width*100)
        total+=part*rate
        left-=part
    if left:raise ValueError('incomplete bands')
    amount=div(total,100)
    if year==2025:amount=max(amount,bp(base,100))
    return relief,charge,amount
def quote(g,year=2026,rent=0,nhf=False):
    if g<0:raise ValueError('negative gross')
    p=bp(g,800);h=bp(g,250) if nhf else 0
    relief,charge,t=tax(year,(g-p-h)*12,rent)
    t=div(t,12)
    return dict(gross=g,pension=p,nhf=h,paye=t,net=g-p-h-t,employer_pension=bp(g,1000),annual_relief=relief,annual_taxable=charge)
def gross_up(target,year=2026,rent=0,nhf=False):
    if target<15000000:raise ValueError('Pilot target minimum NGN 150000')
    l,h=0,target//50+1
    while l<h:
        m=(l+h)//2
        if quote(m*100,year,rent,nhf)['net']<target:l=m+1
        else:h=m
    return quote(l*100,year,rent,nhf)
def save(name,rows):
    if not rows:raise ValueError('No rows: '+name)
    OUT.mkdir(exist_ok=True)
    with (OUT/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def load():
    db=sqlite3.connect((ROOT/'source/data/paycore.sqlite').as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    def get(t):return [dict(r) for r in db.execute('select * from '+t)]
    tables={k:get(k) for k in 'employees contracts terms events loans elections openings runs rules payroll staging'.split()}
    db.close()
    return tables
def dated(items,start,end,label):
    a=[r for r in items if r['starts']<=end and (not r['ends'] or r['ends']>=start)]
    if len(a)!=1 or a[0]['starts']>start or (a[0]['ends'] and a[0]['ends']<end):
        raise ValueError('Missing, overlapping or split period: '+label+' '+str([(r['starts'],r['ends']) for r in a]))
    return a[0]
def simulate(t):
    terms=defaultdict(list);events=defaultdict(list);elections=defaultdict(list)
    contracts={r['emp']:r for r in t['contracts']}
    emp=defaultdict(list)
    for r in t['employees']:emp[r['company']].append(r['emp'])
    for r in t['terms']:
        if not r['approval']:raise ValueError('unapproved salary')
        terms[r['emp']].append(r)
    for r in t['elections']:elections[r['emp'],r['scheme']].append(r)
    used=set()
    for r in t['events']:
        if not r['approval'] or r['event_id'] in used:raise ValueError('invalid event')
        used.add(r['event_id']);events[r['emp'],r['period']].append(r)
    loans=defaultdict(list);bal={}
    for r in t['loans']:
        loans[r['emp']].append(r);bal[r['loan_id']]=r['principal']
    ytd={(r['emp'],r['tax_year']):[r['prior_gross'],r['prior_paye']] for r in t['openings']}
    results=[];ledger=[];processed=0
    for run in sorted(t['runs'],key=lambda a:(a['period'],a['company'])):
        c=run['company'];m=run['period'];rid=run['run']
        day=date.fromisoformat(m);y=day.year;days=calendar.monthrange(y,day.month)[1]
        last=day.replace(day=days).isoformat()
        rates={r['rule_id'][:-4]:r['rate_bp'] for r in t['rules'] if r['starts']<=m<=r['ends']}
        rates.update(CFG['company_overrides_bp'].get(c,{}))
        for e in sorted(emp[c]):
            contract=contracts[e];start=max(m,contract['hired']);end=min(last,contract['last_paid'] or last)
            if start>end:continue
            term=dated(terms[e],start,end,e)
            def elected(k):return dated(elections[e,k],start,end,e+k)['eligible']
            pr=rates['pension']*elected('pension');er=rates['employer_pension']*elected('pension')
            hr=rates['NHF']*elected('NHF')
            items=dict(bonus=0,commission=0,overtime=0,arrears=0,unpaid_days=0)
            for v in events[e,m]:
                processed+=1
                items[v['code']]+=v['units']*(1 if v['code']=='unpaid_days' else v['rate'])
            paid=(date.fromisoformat(end)-date.fromisoformat(start)).days+1-items.pop('unpaid_days')
            if paid<=0:raise ValueError('Review leave: '+e)
            keys=['basic','housing','transport','extra']
            weights=CFG['structures_pct'].get(term['structure'])
            if weights is not None:
                if len(weights)!=4 or sum(weights)!=100 or min(weights)<0:raise ValueError('Invalid structure')
                original=sum(term[k] for k in keys)
                term={k:div(original*w,100) for k,w in zip(keys,weights)}
                term['basic']+=original-sum(term.values())
            full=sum(term[k] for k in keys)
            portions={k:div(term[k]*paid,days) for k in keys}
            rec=div(full*paid,days)
            portions['basic']+=rec-sum(portions.values())
            pension_base=sum(portions[k] for k in CFG['pensionable'])
            g=rec+sum(items.values());p=bp(pension_base,pr);h=bp(g,hr)
            base,held=ytd[e,y];base+=g-p-h
            remaining=0 if m<=(contract['last_paid'] or '9999')<=last else 12-day.month
            future=full-bp(sum(term[k] for k in CFG['pensionable']),pr)-bp(full,hr)
            projection=base+future*remaining
            rent=CFG['annual_rent_ngn'].get(e,{}).get(str(y),0)*100
            relief,charge,annual=tax(y,projection,rent)
            withholding=max(0,div(annual-held,remaining+1))
            ytd[e,y]=[base,held+withholding]
            recovery=0
            for loan in loans[e]:
                key=loan['loan_id']
                if loan['first_due']<=m and bal[key]:
                    pay=min(loan['instalment'],bal[key]);bal[key]-=pay;recovery+=pay
                    ledger.append(dict(run=rid,emp=e,loan=key,amount=pay,balance=bal[key]))
            net=g-p-h-withholding-recovery
            if net<0:raise ValueError('Negative net '+e+' '+m)
            ep=bp(pension_base,er);ns=bp(g,rates['NSITF']);it=bp(g,rates['ITF'])
            results.append(dict(run=rid,company=c,period=m,emp=e,paid_days=paid,**portions,**items,gross=g,pension=p,nhf=h,
                projected_base=projection,annual_relief=relief,annual_taxable=charge,annual_tax=annual,previous_tax=held,
                paye=withholding,refund_review=max(0,held-annual),recovery=recovery,net=net,employer_pension=ep,
                nsitf=ns,itf_accrual=it,cost=g+ep+ns+it,final_period=int(remaining==0)))
    if processed!=len(used):raise ValueError('Unmatched events')
    return results,ledger
def reconcile(staged,old,tokens):
    seen=set();issues=[]
    for s in sorted(staged,key=lambda x:x['source_row']):
        k=s['run'],s['emp'];p=old.get(k);errors=[]
        if k in seen:errors.append('Duplicate')
        if not p:errors.append('Unknown')
        if s['bank_token']!=tokens.get(s['emp']):errors.append('Invalid token')
        if p and s['net']!=p['net']:errors.append('Net mismatch')
        if p and s['gross']!=p['gross']:errors.append('Gross mismatch')
        if errors:issues.append(dict(row=s['source_row'],run=k[0],emp=k[1],issue=' / '.join(errors),net_delta=s['net']-(p['net'] if p and k not in seen else 0)))
        seen.add(k)
    for k in sorted(set(old)-seen):issues.append(dict(row='',run=k[0],emp=k[1],issue='Missing payment',net_delta=-old[k]['net']))
    return issues
def build():
    t=load();rows,ledger=simulate(t)
    old={(r['run'],r['emp']):r for r in t['payroll']}
    dec={k:r for k,r in old.items() if k[0].endswith('2026-12')}
    flags=reconcile(t['staging'],dec,{r['emp']:r['bank_token'] for r in t['employees']})
    groups=defaultdict(Counter);journal=[];bridge=[]
    for r in rows:
        k=r['run'],r['emp'];o=old[k];tot=groups[k[0]]
        for col in ['gross','pension','nhf','paye','recovery','net','employer_pension','nsitf','itf_accrual','cost','refund_review']:tot[col]+=r[col]
        tot['people']+=1;tot['legacy_net']+=o['net']
        bridge.append(dict(run=k[0],emp=k[1],legacy_paye=o['paye'],revised_paye=r['paye'],net_change=r['net']-o['net']))
    for run,a in groups.items():
        for account in ['gross','employer_pension','nsitf','itf_accrual','net','paye','pension','nhf','recovery']:
            v=a[account]
            if account in ['gross','employer_pension','nsitf','itf_accrual']:
                journal.append(dict(run=run,account=account+'_expense',debit=v,credit=0))
            if account!='gross':
                journal.append(dict(run=run,account='loan_receivable' if account=='recovery' else account+'_payable',debit=0,credit=v))
    save('review',[r for r in rows if r['refund_review']] or [dict(status='No open cases')])
    save('register',rows);save('recoveries',ledger);save('exceptions',flags);save('bridge',bridge);save('journal',journal)
    save('monthly',[dict(run=k,**a) for k,a in groups.items()])
    save('monthly_NGN',[dict(run=k,people=a['people'],**{col:cash(val) for col,val in a.items() if col!='people'},net_change=cash(a['net']-a['legacy_net'])) for k,a in groups.items()])
    save('december_NGN',[{key:val if key in ('emp','period','company','run','paid_days','final_period') else cash(val) for key,val in r.items()} for r in rows if r['period']=='2026-12-01'])
    print(len(rows),'employee months |',len(groups),'runs |',len(flags),'legacy payment issues | HOLD')
    for yr in ('2025','2026','2026-12'):
        subset=[a for a in rows if a['period'].startswith(yr)]
        print(yr,len(subset),{col:cash(sum(a[col] for a in subset)) for col in ['gross','net','paye','refund_review']})
    print('Original payment excess NGN',cash(sum(i['net_delta'] for i in flags)))
if __name__=='__main__':
    a=argparse.ArgumentParser();g=a.add_mutually_exclusive_group()
    g.add_argument('--gross',type=int);g.add_argument('--target',type=int)
    a.add_argument('--rent',type=int,default=0);a.add_argument('--nhf',action='store_true')
    args=a.parse_args()
    if args.gross is None and args.target is None:build()
    else:
        if args.gross is not None and args.gross<150000: a.error('Pilot minimum NGN 150000')
        for y in (2025,2026):
            f,v=(quote,args.gross) if args.gross is not None else (gross_up,args.target)
            print(y,{k:cash(n) for k,n in f(v*100,y,args.rent*100,args.nhf).items()})
