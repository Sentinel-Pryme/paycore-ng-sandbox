"""PayCore NG 5D. Local synthetic pilot. No static file server."""
import sys,os,sqlite3,io,csv,json,secrets,hashlib,time,base64,zipfile,re,copy
from pathlib import Path
from datetime import date,timedelta
from contextlib import contextmanager
from collections import Counter,defaultdict
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import Response,HTMLResponse,JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from urllib.parse import urlparse
from openpyxl import load_workbook,Workbook
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'Phase3'))
import engine
from payslips import statement
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
_env_hosts=os.environ.get('ALLOWED_HOSTS','').strip()
_hosts=[h.strip() for h in _env_hosts.split(',') if h.strip()] if _env_hosts else ['*']
if _hosts!=['*']:
    _hosts=list(dict.fromkeys(_hosts+['127.0.0.1','localhost','testserver']))
app.add_middleware(TrustedHostMiddleware,allowed_hosts=_hosts)
PUBLIC_DEMO=os.environ.get('PUBLIC_DEMO','')=='1'
DEMO_PASSWORD=os.environ.get('DEMO_PASSWORD','').strip()
@app.on_event('startup')
def _startup_init():
    init()
HOME=Path(os.environ.get('PAYCORE_HOME',ROOT/'local'))
ROLES={'payroll':'Analyst','hr':'HR','finance':'Finance','audit':'Auditor','ah001':'Employee','ap001':'Employee','hrlead':'HR','checker':'Finance','signer':'Finance'}
STAFF_USERS={'hr','payroll','finance','audit'}
ROUTES={'Onboarding':['hr','payroll','hrlead'],'Promotion':['hr','payroll','hrlead'],
        'Transfer':['hr','payroll','hrlead'],'Exit':['hr','payroll','hrlead'],
        'Advance':['employee','hr','finance'],'Pay query':['employee','payroll'],
        'Correction':['payroll','hr','finance'],'Finding':['audit','payroll','hr'],
        'Document check':['hr','hrlead']}
COMP={r['company']:r['name'] for r in csv.DictReader((ROOT/'Phase3/source/data/companies.csv').open())}
T=engine.load()
RAW,LEDGER=engine.simulate(T)
STAFF={r['emp']:r for r in T['employees']}
BASE=defaultdict(list)
for r in RAW:BASE[r['run']].append(r)
ISSUES=list(csv.DictReader((ROOT/'Phase3/results/exceptions.csv').open()))
def digest(p,s):return hashlib.pbkdf2_hmac('sha256',p.encode(),s,600000)
def init():
    HOME.mkdir(mode=0o700,parents=True,exist_ok=True)
    with sqlite3.connect(HOME/'pilot.db') as d:
        d.executescript("""
        CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,salt BLOB,pw BLOB);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,name TEXT,expires REAL);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,ts TEXT DEFAULT CURRENT_TIMESTAMP,actor TEXT,scope TEXT,action TEXT);
        CREATE TABLE IF NOT EXISTS versions(run TEXT,v INTEGER,state TEXT,PRIMARY KEY(run,v));
        CREATE TABLE IF NOT EXISTS postings(run TEXT,emp TEXT,amount INTEGER,PRIMARY KEY(run,emp));
        CREATE TABLE IF NOT EXISTS batches(id INTEGER PRIMARY KEY,signature TEXT UNIQUE,payload TEXT);
        """)
        d.executescript("""
        CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY, run TEXT, kind TEXT, emp TEXT,
            owner TEXT, detail TEXT, amount INTEGER, step INTEGER, status TEXT, timeline TEXT);
        CREATE TABLE IF NOT EXISTS planning(run TEXT PRIMARY KEY,budget INTEGER,reference TEXT,paid_version INTEGER);
        """)
        d.execute("CREATE TABLE IF NOT EXISTS submissions(owner TEXT,request_id TEXT,case_id INTEGER,PRIMARY KEY(owner,request_id))")
        if 'revision' not in [row[1] for row in d.execute('PRAGMA table_info(planning)')]:
            d.execute('ALTER TABLE planning ADD COLUMN revision INTEGER NOT NULL DEFAULT 0')
        lines=[]
        for user,role in ROLES.items():
            if d.execute("SELECT 1 FROM users WHERE name=?",(user,)).fetchone():continue
            pw=DEMO_PASSWORD if (PUBLIC_DEMO and DEMO_PASSWORD) else secrets.token_urlsafe(12)
            salt=os.urandom(16)
            d.execute('INSERT INTO users VALUES(?,?,?)',(user,salt,digest(pw,salt)))
            label={'checker':'Reviewer','signer':'Signatory','hrlead':'HR-Manager','payroll':'Payroll'}.get(user,role)
            lines.append(f'{label:10} {user:10} {pw}')
        if lines:
            d.execute('DELETE FROM sessions')
            path=HOME/'demo-logins.txt'
            before=path.read_text() if path.exists() else 'Role       Username   Password'
            path.write_text(before.rstrip()+'\n'+'\n'.join(lines)+'\n')
            path.chmod(0o600)
def require(ok,msg,code=422):
    if not ok:raise HTTPException(code,msg)
def audit(d,u,k,a):d.execute('INSERT INTO audit(actor,scope,action) VALUES(?,?,?)',(u,k,a))
def scope(u):return ['AP'] if u=='audit' else list(COMP)
def check(u,c):
    require(u in STAFF_USERS and c in scope(u),'Company access denied',403)
@contextmanager
def transaction(req,k=''):
    d=sqlite3.connect(HOME/'pilot.db',timeout=10)
    u='anonymous'
    try:
        d.execute('BEGIN IMMEDIATE')
        r=d.execute('SELECT name FROM sessions WHERE token=? AND expires>?',(req.cookies.get(session_key(req),''),time.time())).fetchone()
        require(r,'Sign in again',401);u=r[0]
        require(req.headers.get('x-pc-user',u)==u,'Active account changed. Sign in again.',401)
        yield d,u
        d.commit()
    except HTTPException as exc:
        d.rollback()
        audit(d,u,str(k)[:20],'Denied '+req.url.path[:80]+' '+str(exc.detail)[:180]);d.commit()
        raise
    finally:d.close()
@app.middleware('http')
async def local(req,call_next):
    if req.method!='GET':
        origin=req.headers.get('origin','')
        base=str(req.base_url).rstrip('/')
        fwd_proto=req.headers.get('x-forwarded-proto','').split(',')[0].strip()
        if fwd_proto and base.startswith('http://'):
            base=fwd_proto+base[4:]
        host_hdr=req.headers.get('x-forwarded-host') or req.headers.get('host','')
        origin_ok=(not origin) or (origin.rstrip('/')==base) or (host_hdr and urlparse(origin).netloc==host_hdr)
        if req.headers.get('x-paycore')!='pilot' or not origin_ok:
            return Response(status_code=403)
    if int(req.headers.get('content-length','0'))>3000000:return Response(status_code=413)
    res=await call_next(req)
    res.headers['Cache-Control']='no-store'
    res.headers['X-Frame-Options']='DENY'
    res.headers['X-Content-Type-Options']='nosniff'
    return res
def session_key(req):
    if PUBLIC_DEMO:return 'paycore_session'
    # Local pilots can run on different ports in the same browser.
    return 'paycore_'+str(req.url.port or 80)
@app.get('/demo-info')
def demo_info():
    if not PUBLIC_DEMO or not DEMO_PASSWORD:
        return JSONResponse({'enabled':False})
    labels=[
        ('hrlead','HR Manager','Approves people decisions & document checks'),
        ('hr','HR','Initiates pay changes & reviews payroll variances'),
        ('payroll','Payroll','Validates runs, statements & locks signed payroll'),
        ('finance','Finance','Approves runs, budgets & uploads bank CSVs'),
        ('checker','Payment Reviewer','Inspects payment lines & confirms match'),
        ('signer','Signatory','Signs reviewed schedule before Payroll lock'),
        ('audit','Audit','Read-only ApexPay controls & audit findings'),
        ('ah001','Employee (AH001)','Personal payslips, YTD & queries'),
        ('ap001','Employee (AP001)','Personal payslips, YTD & advances'),
    ]
    return JSONResponse({'enabled':True,'password':DEMO_PASSWORD,'accounts':[{'user':u,'label':l,'note':n} for u,l,n in labels]})
@app.post('/login')
def login(b:dict,req:Request):
    u=str(b.get('user',''));pw=str(b.get('password',''))
    with sqlite3.connect(HOME/'pilot.db') as d:
        r=d.execute('SELECT salt,pw FROM users WHERE name=?',(u,)).fetchone()
        if not r or not secrets.compare_digest(digest(pw,r[0]),r[1]):
            audit(d,'anonymous','','Failed login');return JSONResponse({'detail':'Invalid credentials'},401)
        token=secrets.token_urlsafe(32)
        d.execute('DELETE FROM sessions WHERE expires<=? OR token=?',(time.time(),req.cookies.get(session_key(req),'')))
        d.execute('INSERT INTO sessions VALUES(?,?,?)',(token,u,time.time()+2700));audit(d,u,'','Sign in')
    is_https=req.url.scheme=='https' or req.headers.get('x-forwarded-proto','').startswith('https')
    res=JSONResponse({'role':ROLES[u]});res.set_cookie(session_key(req),token,httponly=True,samesite='lax',secure=is_https,max_age=2700)
    return res
@app.post('/logout')
def logout(req:Request):
    with sqlite3.connect(HOME/'pilot.db') as d:d.execute('DELETE FROM sessions WHERE token=?',(req.cookies.get(session_key(req),''),))
    res=Response(status_code=204);res.delete_cookie(session_key(req));return res
def current(d,k,version=None):
    require(k in BASE,'Unknown period')
    r=d.execute('SELECT state FROM versions WHERE run=? AND (? IS NULL OR v=?) ORDER BY v DESC LIMIT 1',(k,version,version)).fetchone()
    if r:return json.loads(r[0])
    require(version in (None,1),'Unknown version')
    return dict(v=1,stage=0,fixed=[],reviewed=False,bank=False,rows=BASE[k],changes={},parent=None,locked_base=None,itf=False,maker='')
def save(d,k,s,u,note):
    s['revision']=s.get('revision',0)+1
    d.execute('INSERT INTO versions VALUES(?,?,?) ON CONFLICT(run,v) DO UPDATE SET state=excluded.state',(k,s['v'],json.dumps(s)))
    audit(d,u,k,'v'+str(s['v'])+' '+note)
def roster(d):
    data=copy.deepcopy(STAFF)
    for (payload,) in d.execute('SELECT payload FROM batches ORDER BY id'):
        for r in json.loads(payload):data[r['emp']].update(r)
    return data
def itf(count,zone,gross):
    return dict(eligible=count>=25 and not zone,accrual=engine.bp(gross,100) if count>=25 and not zone else 0,review_required=True)
def journal_ok(rows):
    if not rows or len({r['emp'] for r in rows})!=len(rows):return False
    for r in rows:
        if r['net']+sum(r[k] for k in ('recovery','paye','pension','nhf'))!=r['gross']:return False
        if r['net']<0 or r['gross']!=sum(r[k] for k in ['basic','housing','transport','extra','bonus','commission','arrears','overtime']):return False
        if r['cost']!=r['gross']+r['employer_pension']+r['nsitf']+r['itf_accrual']:return False
    debit=sum(r['cost'] for r in rows)
    return debit==sum(sum(r[k] for k in ['net','recovery','paye','pension','nhf','employer_pension','nsitf','itf_accrual']) for r in rows)
def revised(k,changes):
    if not changes:return BASE[k]
    t=copy.deepcopy(T)
    start=k[2:]+'-01'
    for a in list(t['terms']):
        if a['emp'] in changes and a['starts'][:7]<=k[2:]<=(a['ends'] or '9999')[:7]:
            if a['starts']<start:
                t['terms'].append(dict(a,ends=(date.fromisoformat(start)-timedelta(days=1)).isoformat()))
                a['starts']=start
            a['basic']=changes[a['emp']]
    return [r for r in engine.simulate(t)[0] if r['run']==k]
def schedule(d,k,s):
    old={} if not s['locked_base'] else {r['emp']:r['net'] for r in current(d,k,s['locked_base'])['rows']}
    return {r['emp']:r['net']-old.get(r['emp'],0) for r in s['rows'] if r['net']!=old.get(r['emp'])}
def snapshot(d,u,k,s):
    a={key:v for key,v in s.items() if key not in ('rows','changes','locked_profiles','verified_lines')}
    a['revision']=s.get('revision',0)
    if u=='payroll' and s['stage']==4:
        a['statement_names']={e:person['full_name'] for e,person in s.get('locked_profiles',{}).items()}
    a['log']=[[ts,actor+' • '+action] for ts,actor,action in d.execute('SELECT ts,actor,action FROM audit WHERE scope=? ORDER BY id',(k,))]
    a['itfInfo']=itf(len(s['rows']),False,sum(r['gross'] for r in s['rows']))
    return a
@app.get('/data')
def data(req:Request):
    with transaction(req) as (d,u):
        require(u in STAFF_USERS,'Use your assigned workspace',403)
        cs=scope(u);allowed=lambda e:e[:2] in cs
        reg=[];store={}
        for k in BASE:
            if not allowed(k):continue
            s=current(d,k)
            store[k+'-01']=snapshot(d,u,k,s);reg.extend(s['rows'])
        return JSONResponse(dict(user=u,role=ROLES[u],policy=engine.CFG,companies={c:COMP[c] for c in cs},store=store,
            staff={e:profile(u,a) for e,a in roster(d).items() if allowed(e)},contracts={r['emp']:r for r in T['contracts'] if allowed(r['emp']) and u in ('hr','payroll')},
            desk=inbox(d,u),planning=plans(d) if u=='finance' else {},
            loans=[r for r in T['loans'] if allowed(r['emp']) and u=='payroll'],payments=[dict(run=r['run'],emp=r['emp'],loan=r['loan'],amount=r['amount'],balance=r['balance']) for r in LEDGER if allowed(r['emp']) and u=='payroll'],
            issues=[r for r in ISSUES if allowed(r['emp'])],keys=fields(u),rows=[[r[key] for key in fields(u)] for r in reg]))
@app.get('/history/{k}/{v}')
def history(k:str,v:int,req:Request):
    with transaction(req,k) as (d,u):
        check(u,k[:2]);s=current(d,k,v)
        return dict(v=v,stage=s['stage'],parent=s['parent'],rows=[{key:r[key] for key in fields(u)} for r in s['rows']])
@app.get('/pdf/{emp}/{m}')
def pdf(emp:str,m:str,req:Request):
    k=emp[:2]+m
    with transaction(req,k) as (d,u):
        if ROLES[u]=='Employee':require(emp==u.upper(),'Personal payslip only',403)
        else:require(u=='payroll','Personal statements or payroll only',403)
        s=current(d,k)
        if ROLES[u]=='Employee' and s['stage']!=4:
            s=current(d,k,s['locked_base']) if s['locked_base'] else {'rows':BASE[k]}
            rows=s['rows']
        else:rows=s['rows']
        row=next((r for r in rows if r['emp']==emp),None);require(row,'No statement',404)
        audit(d,u,k,'Viewed statement '+emp)
        return Response(statement({k:str(v) for k,v in row.items()},(s.get('locked_profiles') or roster(d))[emp],COMP[emp[:2]]),media_type='application/pdf')
def post_recoveries(d,k,rows):
    for r in rows:
        if r['recovery']:
            d.execute('INSERT INTO postings VALUES(?,?,?)',(k,r['emp'],r['recovery']))
def reason_required(prior,current):return not prior or abs(current-prior)*10>prior
def variance(d,k,rows):
    prior=max((p for p in BASE if p[:2]==k[:2] and p<k),default=None)
    old={r['emp']:r['net'] for r in current(d,prior)['rows']} if prior else {}
    return any(reason_required(old.get(r['emp']),r['net']) for r in rows)
def validate_version(s,b):
    require(all(type(b.get(key)) is int for key in ('v','stage','revision')) and
            (b['v'],b['stage'],b['revision'])==(s['v'],s['stage'],s.get('revision',0)),
            'This payroll changed. Refresh before acting again.',409)
@app.post('/run/{k}')
def action(k:str,b:dict,req:Request):
    with transaction(req,k) as (d,u):
        check(u,k[:2]);s=current(d,k);validate_version(s,b)
        op=b.get('op');stage=s['stage'];role=ROLES[u];note=str(b.get('note','')).strip()
        require(len(note)<=140 and not re.search(r'[<>&]',note),'Use plain text up to 140 characters')
        require(stage!=4 or op=='correct','Locked. Create a linked correction.',409)
        if op in ['edit','correct']:
            require(u=='hr','HR initiates basic pay changes',403)
            require((stage==4)==(op=='correct') and len(note)>=5,'Add a change reason')
            emp=b.get('emp');amount=b.get('basic')
            require(isinstance(emp,str) and emp in {r['emp'] for r in s['rows']} and type(amount)==int and 100000<=amount<=10000000000,'Enter employee ID and monthly basic pay in range')
            if stage==4:s['locked_base']=s['v']
            s.pop('locked_profiles',None)
            if not d.execute('SELECT 1 FROM versions WHERE run=?',(k,)).fetchone():save(d,k,s,u,'Initial snapshot')
            s['changes'][emp]=amount
            try:new=revised(k,s['changes'])
            except ValueError as ex:raise HTTPException(422,str(ex))
            require(new!=s['rows'],'No change in pay')
            s.update(clearance='',file_ref='',verified_lines={},return_note='',review_note='',checked_at='',parent=s['v'],v=s['v']+1,rows=new,stage=0,maker='',reviewed=False,itf=False,bank=False)
            if s['locked_base']:
                delta=schedule(d,k,s)
                require(delta and min(delta.values())>0,
                        'Only positive corrections can be paid here. Route reductions for separate recovery review. The existing version is unchanged.')
            note=emp+' '+note
        elif op=='fix':
            require(role=='Analyst','Analyst only',403)
            key=b.get('row')
            require(isinstance(key,str) and key in {x['row'] for x in ISSUES if x['run']==k} and key not in s['fixed'],'Unknown or already reviewed')
            s['fixed'].append(key);note='Legacy row '+key
        elif op=='refer':
            require(role=='HR','HR only',403);s['reviewed']=True
        elif op=='return':
            require((role,stage) in [('HR',1),('Finance',2)] and len(note)>=5,'Reviewer and reason required',403)
            s.update(stage=0,bank=False,itf=False)
        elif op=='advance':
            require(role==['Analyst','HR','Finance','Analyst'][stage],'Wrong role for this step',403)
            require(journal_ok(s['rows']),'Journal imbalance. Cannot advance')
            if stage==0:s['maker']=u
            if stage==1:
                require(not variance(d,k,s['rows']) or len(note)>=5,'Variance reason required')
                assessment=itf(len(s['rows']),False,sum(r['gross'] for r in s['rows']))
                require(assessment['eligible'],'Outside pilot scope. Reassess ITF before advancing')
                require(b.get('itf') is True,'Confirm pilot ITF applicability')
                s['itf']=True
            if stage==2:
                require(s['maker']!=u,'Self approval denied',403)
                require(s['itf'] and (s['reviewed'] or not any(x['refund_review'] for x in s['rows'])),'Complete eligibility and withholding review')
                require(all(x['row'] in s['fixed'] for x in ISSUES if x['run']==k),'Resolve legacy exceptions')
            if stage==3:
                require(s['bank'],'Reconcile an independent bank file before locking')
                require(s.get('clearance')=='Signed','Independent review and signature required')
                if not s['locked_base']:post_recoveries(d,k,s['rows'])
                profiles=roster(d)
                s['locked_profiles']={r['emp']:profiles[r['emp']] for r in s['rows']}
            s['stage']+=1;op=['Calculated','HR reviewed ITF','Approved','Locked'][stage]
        else:raise HTTPException(422,'Unknown action')
        save(d,k,s,u,op+' '+note)
        return dict(stage=s['stage'],v=s['v'])

FIELDS=['company','staff_id','full_name','department','residence']
BANK=['run','version','employee','bank_token','net_kobo']
def extract(b,fields):
    try:
        raw=base64.b64decode(b['file'],validate=True)
        require(len(raw)<=2000000,'Use a CSV or XLSX up to 2 MB')
        if raw[:2]==b'PK':
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                require(sum(f.file_size for f in z.infolist())<12000000,'Workbook too large')
            wb=load_workbook(io.BytesIO(raw),read_only=True,keep_links=False)
            try:
                require(len(wb.sheetnames)==1 and (wb.active.max_row or 0)<=2001 and (wb.active.max_column or 0)<=10,'Use one sheet and at most 2000 rows')
                rows=[]
                for r in wb.active.values:
                    require(len(rows)<2001 and len(r)<=10,'Workbook exceeds the row or column limit')
                    rows.append([str(v).strip() if v is not None else '' for v in r])
            finally:wb.close()
        else:
            rows=[]
            for row in csv.reader(io.StringIO(raw.decode('utf-8-sig')),strict=True):
                require(len(rows)<2001,'Use at most 2000 data rows')
                rows.append([v.strip() for v in row])
    except HTTPException:raise
    except Exception:raise HTTPException(422,'Unreadable file. Use CSV or XLSX.')
    require(2<=len(rows)<=2001 and rows[0]==fields,'Expected header '+','.join(fields)+' and 1 to 2000 data rows')
    for n,row in enumerate(rows[1:],2):require(len(row)==len(fields),f'Row {n} column count')
    return rows[1:]
def csvout(name,rows):
    f=io.StringIO();csv.writer(f).writerows(rows)
    return Response(f.getvalue(),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename="{name}.csv"'})
@app.get('/template')
def template(req:Request):
    with transaction(req) as (d,u):
        require(u=='hr','HR only',403)
        return csvout('staff',[FIELDS]+[[r[k] for k in FIELDS] for r in roster(d).values()])
@app.post('/import')
def ingest(b:dict,req:Request):
    with transaction(req,'import') as (d,u):
        require(u=='hr','HR only',403)
        rows=extract(b,FIELDS);batch={};counts=Counter()
        for n,(c,i,name,dept,place) in enumerate(rows,2):
            e=c+i.zfill(3)
            require(re.fullmatch('[0-9]{1,3}',i) and c in COMP and e in STAFF,f'Row {n} company/staff_id unknown in pilot')
            require(e not in batch,f'Row {n} duplicate staff_id {e}')
            for f,val in zip(FIELDS[2:],(name,dept,place)):
                require(re.fullmatch("[A-Za-z][A-Za-z .'-]{1,59}",val),f'Row {n} invalid {f}')
            batch[e]=dict(emp=e,full_name=name,department=dept,residence=place);counts[c]+=1
        payload=json.dumps([batch[k] for k in sorted(batch)])
        batch_key=hashlib.sha256(payload.encode()).hexdigest()
        # Bind the confirmation to the staff records the reviewer actually previewed.
        staff=roster(d)
        current_profiles=json.dumps([staff[k] for k in sorted(batch)],sort_keys=True)
        sig=hashlib.sha256((payload+current_profiles).encode()).hexdigest()
        old=d.execute('SELECT id FROM batches WHERE signature=?',(batch_key,)).fetchone()
        if old:raise HTTPException(409,'Already imported as batch '+str(old[0]))
        result=dict(counts=counts,total=len(rows),preview=list(batch.values())[:4],signature=sig)
        if b.get('confirm'):
            require(b['confirm']==sig,'The file or staff details changed. Preview again before saving.',409)
            result['batch']=d.execute('INSERT INTO batches(signature,payload) VALUES(?,?)',(batch_key,payload)).lastrowid
            audit(d,u,'import','Batch '+str(result['batch'])+' profiles '+str(len(rows)))
        return result
@app.get('/schedule/{k}/{v}')
def export(k:str,v:int,req:Request):
    with transaction(req,k) as (d,u):
        check(u,k[:2]);require(u in ['payroll','finance'],'Finance or analyst only',403)
        s=current(d,k)
        require(s['stage'] in [3,4] and v==s['v'],'Approved current version only',409)
        a=schedule(d,k,s)
        require(all(x>0 for x in a.values()),'Negative correction needs separate recovery review')
        audit(d,u,k,'Control schedule v'+str(v))
        return csvout(f'{k}-v{v}',[BANK]+[[k,v,e,STAFF[e]['bank_token'],amt] for e,amt in a.items()])
@app.post('/bank/{k}')
def reconcile(k:str,b:dict,req:Request):
    with transaction(req,k) as (d,u):
        check(u,k[:2]);require(u=='finance','Finance only',403)
        s=current(d,k);validate_version(s,b);require(s['stage']==3,'Approval required',409)
        a=schedule(d,k,s);bank={};errors=[]
        for i,(run,v,e,token,net) in enumerate(extract(b,BANK),2):
            require((run,v)==(k,str(s['v'])),f'Row {i} run/version mismatch')
            require(e in a and e not in bank and token==STAFF[e]['bank_token'],f'Row {i} invalid or repeated payee/token')
            require(re.fullmatch('[0-9]{1,15}',net) and int(net)>0,f'Row {i} invalid net_kobo')
            bank[e]=int(net)
            if a[e]!=bank[e]:errors.append('Amount '+e)
        if bank.keys()!=a.keys():errors.append('Missing payees')
        delta=sum(bank.values())-sum(a.values())
        msg=f"v{s['v']} • NGN {engine.cash(delta)} difference • "+(', '.join(errors[:4]) if errors else 'Matched')
        if errors and s.get('bank') and s.get('file_ref'):
            raise HTTPException(422,'The existing payment file is unchanged. '+msg)
        s['bank']=not errors and delta==0
        s['verified_lines']=bank if s['bank'] else {}
        s['file_ref']=secrets.token_hex(6)
        s['return_note']=''
        s['review_note']=''
        s['checked_at']=''
        s['clearance']='Matched' if s['bank'] else 'Mismatch'
        save(d,k,s,u,msg+' file '+s['file_ref'])
        return dict(matched=s['bank'],message=msg)
@app.get('/')
def index():
    return HTMLResponse((ROOT/'shell.html').read_text(encoding='utf8').replace('/*APP*/',(ROOT/'boot.js').read_text(encoding='utf8').replace('/*CODE*/',(ROOT/'app.js').read_text(encoding='utf8')).replace('/*DESK*/',(ROOT/'desk.js').read_text(encoding='utf8'))))
@app.get('/me')
def who(req:Request):
    with transaction(req) as (d,u):return dict(user=u,role=ROLES[u])
def fields(u):
    keys=list(RAW[0])
    if u=='payroll':return keys
    keep='run emp company period gross net paye refund_review cost'.split()
    if u=='hr':keep+=['basic','paid_days','bonus','arrears']
    else:keep+=['pension','nhf','employer_pension','nsitf','itf_accrual','recovery','bonus','arrears']
    return keep

def profile(u,x):
    return {k:v for k,v in x.items() if k!='bank_token' and
            (u in ('hr','payroll') or k in ['emp','company','department'])}

def plans(d):
    return {k:dict(budget=b,reference=r,version=v,revision=rev) for k,b,r,v,rev in d.execute('SELECT run,budget,reference,paid_version,revision FROM planning')}

def plain(s):
    require(isinstance(s,str) and 5<=len(s.strip())<=180 and not re.search(r'[<>&\n\r]',s),'Enter 5 to 180 characters of plain text')
    return s.strip()

def requests_for(d,u):
    items=[]
    for n,k,kind,e,owner,text,amount,i,status,log in d.execute('SELECT * FROM requests ORDER BY id DESC'):
        route=ROUTES[kind]
        if u!=owner and u not in route[1:]:continue
        dest=route[i] if status=='Open' else ''
        items.append(dict(id=n,run=k,kind=kind,emp=e,owner=owner,detail=text,amount=amount,step=i,
                          status=status,next=dest,history=json.loads(log)))
    return items

def inbox(d,u):
    return dict(items=requests_for(d,u),create=[k for k,r in ROUTES.items() if r[0]==('employee' if ROLES[u]=='Employee' else u)])

@app.post('/request')
def new_request(b:dict,req:Request):
    k=b.get('run','')
    with transaction(req,k) as (d,u):
        kind=b.get('kind','')
        require(isinstance(kind,str) and kind in inbox(d,u)['create'],'Not an allowed request type',403)
        require(isinstance(k,str) and k in BASE and k[:2] in scope(u),'Invalid company or period',403)
        e=b.get('emp','')
        if ROLES[u]=='Employee':
            require(e==u.upper() and k.startswith(e[:2]),'Own profile only',403)
        if kind=='Onboarding':e='NEW'
        else:require(isinstance(e,str) and e in STAFF and e.startswith(k[:2]),'Choose an employee in this company')
        note=plain(b.get('detail'))
        submission=b.get('request_id')
        require(isinstance(submission,str) and re.fullmatch('[A-Za-z0-9_-]{12,80}',submission),'Refresh the request form before submitting.')
        prior=d.execute('SELECT case_id FROM submissions WHERE owner=? AND request_id=?',(u,submission)).fetchone()
        if prior:raise HTTPException(409,'Request #'+str(prior[0])+' was already recorded. Refresh the inbox.')
        amt=b.get('amount',0) if kind=='Advance' else 0
        if kind=='Advance':
            require(type(amt)==int and 0<amt<=10000000000,'Enter a positive amount')
            require(not d.execute("SELECT id FROM requests WHERE emp=? AND kind='Advance' AND status='Open'",(e,)).fetchone(),'Open advance already exists',409)
        n=d.execute("INSERT INTO requests(run,kind,emp,owner,detail,amount,step,status,timeline) VALUES(?,?,?,?,?,?,1,'Open',?)",
          (k,kind,e,u,note,amt,json.dumps([u+' submitted']))).lastrowid
        d.execute('INSERT INTO submissions VALUES(?,?,?)',(u,submission,n))
        audit(d,u,k,f'Created {kind} #{n}')
        return {'id':n}

@app.post('/decision/{n}')
def decision(n:int,b:dict,req:Request):
    with transaction(req,'case') as (d,u):
        case=next((t for t in requests_for(d,u) if t['id']==n),None)
        require(case and u==case['next'] and u!=case['owner'],'Assigned reviewer only',403)
        i=case['step']+1
        require(b.get('decision') in ['accept','decline'],'Invalid decision')
        status='Declined' if b['decision']=='decline' else 'Open' if i<len(ROUTES[case['kind']]) else ('Resolved' if case['kind'] in ('Pay query','Finding') else 'Approved')
        case['history'].append(u+' '+b['decision']+' • '+plain(b.get('note')))
        d.execute('UPDATE requests SET step=?,status=?,timeline=? WHERE id=?',(i,status,json.dumps(case['history']),n))
        audit(d,u,case['run'],f"Request #{n} {status}")
        return dict(status=status)

@app.get('/desk')
def desk(req:Request):
    with transaction(req,'desk') as (d,u):
        info=inbox(d,u)
        if ROLES[u]=='Employee':
            e=u.upper();rows=[]
            for k in BASE:
                if not k.startswith(e[:2]):continue
                s=current(d,k)
                if s['stage']!=4:s=current(d,k,s['locked_base']) if s['locked_base'] else {'rows':BASE[k]}
                for r in s['rows']:
                    if r['emp']==e:rows.append({a:r[a] for a in ('run','period','gross','net','paye','pension','nhf','recovery','employer_pension','paid_days')})
            info.update(profile=profile('hr',roster(d)[e]),rows=rows,company=COMP[e[:2]],
                        contract=next(c for c in T['contracts'] if c['emp']==e),
                        loans=[r for r in T['loans'] if r['emp']==e],payments=[r for r in LEDGER if r['emp']==e])
        if u=='hrlead':
            info['companies']=COMP
            staff=roster(d)
            for item in info['items']:
                if item['emp'] in STAFF:
                    who=staff[item['emp']]
                    item['person']=who['full_name']+' / '+who['department']
        if u in ['checker','signer']:
            bank=[]
            for k in BASE:
                s=current(d,k)
                if s['stage']!=3 or not s['bank'] or not s.get('file_ref'):continue
                if s['clearance']!=('Matched' if u=='checker' else 'Checked'):continue
                lines=schedule(d,k,s)
                note,stamp=s.get('review_note',''),s.get('checked_at','')
                if u=='signer' and not note:
                    prefix=f"v{s['v']} Checked {s['file_ref']} • "
                    previous=d.execute("SELECT action,ts FROM audit WHERE actor='checker' AND scope=? AND substr(action,1,?)=? ORDER BY id DESC LIMIT 1",(k,len(prefix),prefix)).fetchone()
                    if previous:note,stamp=previous[0][len(prefix):],previous[1]
                bank.append(dict(k=k,company=COMP[k[:2]],v=s['v'],ref=s['file_ref'],state=s['clearance'],
                                count=len(lines),total=sum(lines.values()),entries=lines if u=='checker' else {},draft=s.get('verified_lines',{}) if u=='checker' else {},
                                review=note,checked_at=stamp,
                                delta=bool(s['locked_base'])))
            info['bank']=bank
            info['history']=[dict(run=k,company=COMP[k[:2]],at=ts,action=msg)
                    for k,ts,msg in d.execute("SELECT scope,ts,action FROM audit WHERE actor=? AND action GLOB 'v[0-9]*' ORDER BY id DESC LIMIT 200",(u,))
                    if k in BASE and any(w in msg for w in (' Checked ',' Signed ',' Returned '))]
        return info

@app.post('/clear/{k}')
def clear(k:str,b:dict,req:Request):
    with transaction(req,k) as (d,u):
        require(u in ('checker','signer'),'Independent review only',403)
        s=current(d,k)
        require(s['stage']==3 and s['bank'] and s.get('file_ref') and s['file_ref']==b.get('ref') and s['v']==b.get('v'),'Expired bank review',409)
        require(s.get('clearance')==('Matched' if u=='checker' else 'Checked'),'Wrong review stage',403)
        if u=='checker' and b.get('decision')=='accept':
            require(s.get('verified_lines') and s['verified_lines']==schedule(d,k,s),'Ask Finance to re-upload the bank file for verification.',409)
        require(b.get('decision') in ('accept','decline'),'Decision required')
        note=plain(b.get('note'))
        if b['decision']=='decline':
            s.update(bank=False,clearance='Returned',return_note=note)
        else:s['clearance']='Checked' if u=='checker' else 'Signed'
        if s['clearance']=='Checked':
            s['review_note']=note
            s['checked_at']=d.execute('SELECT CURRENT_TIMESTAMP').fetchone()[0]
        save(d,k,s,u,s['clearance']+' '+s['file_ref']+' • '+note)
        return {'status':s['clearance']}

@app.post('/plan/{k}')
def plan(k:str,b:dict,req:Request):
    with transaction(req,k) as (d,u):
        require(u=='finance','Finance only',403)
        s=current(d,k);validate_version(s,b)
        old=plans(d).get(k,{})
        rev=old.get('revision',0)
        require(type(b.get('plan_revision')) is int and b['plan_revision']==rev,'This funding record changed. Refresh before saving.',409)
        budget=b.get('budget',old.get('budget'));reference=old.get('reference');v=old.get('version')
        require(type(budget)==int and 0<budget<10**15,'Enter a positive monthly employer cost budget')
        if b.get('reference'):
            require(s['stage']==4,'Lock the run before recording the reference')
            reference=plain(b['reference']);v=s['v']
        d.execute('INSERT OR REPLACE INTO planning(run,budget,reference,paid_version,revision) VALUES(?,?,?,?,?)',(k,budget,reference,v,rev+1))
        audit(d,u,k,'Finance budget or remittance record updated')
        return {'saved':True}

if __name__=='__main__':
    from launch import run
    init()
    run(app, HOME)
