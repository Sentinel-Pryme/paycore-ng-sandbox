'use strict';
const $=id=>document.getElementById(id), sum=(a,k)=>a.reduce((s,x)=>s+Number(x[k]),0), cash=k=>'₦'+(k/100).toLocaleString('en-NG',{minimumFractionDigits:2,maximumFractionDigits:2}), short=k=>k>=1e8?'₦'+(k/1e8).toFixed(2)+'m':cash(k);
const pages=['Overview','Employees','Payroll','Pay components','Statutory','Loans & advances','Payslips','Calculators','Reconciliation','Reports','Settings'];
const paths=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M3 21v-3a6 5 0 0 1 12 0v3 M5 7a4 4 0 1 0 8 0a4 4 0 1 0-8 0 M16 4q7 4 0 7 M18 14q4 1 3 7','M3 5h18v14H3z M3 10h18 M7 15h4','M3 6h18M3 12h18M3 18h18M7 3v6M15 9v6M9 15v6','M12 2l9 4v6q-1 6-9 10Q3 18 3 12V6z M8 12l3 3 5-6','M2 7l10-5 10 5H2 M5 10v8M12 10v8M19 10v8M2 21h20','M5 2h10l4 4v16H5z M9 10h6M9 14h6M9 18h3','M4 2h16v20H4z M8 6h8M8 11h1M12 11h1M16 11h1M8 16h1M12 16h1M16 16h1','M3 8h17l-5-5 M21 16H4l5 5','M3 21V3M3 21h18M8 17V9M13 17V5M18 17v-6','M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18 M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8'];
const all=D.rows.map(a=>Object.fromEntries(D.keys.map((k,i)=>[k,a[i]]))),months=[...new Set(all.map(x=>x.period))].sort(),codes=Object.keys(D.companies);
const fmt=m=>new Date(m+'T12:00:00').toLocaleDateString('en-GB',{month:'short',year:'numeric'}), opts=a=>a.map(([v,t])=>`<option value="${v}">${t}</option>`).join('');
$('co').innerHTML=opts([['','All companies'],...Object.entries(D.companies)]);$('month').innerHTML=opts(months.slice().reverse().map(m=>[m,fmt(m)]));
let page=0,period=months[months.length-1],company='',rows=[],store=D.store,timer,role=D.role;
function toast(s){$('toast').textContent=s;clearTimeout(timer);timer=setTimeout(()=>$('toast').textContent='',3200)}
function table(head,a){return '<div class=scroll><table><thead><tr>'+head.split('|').map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+a.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'+(a.length?'':'<p>No matching records in this selection.</p>')+'</div>'}
const section=(h,t,action='')=>`<section><div class=head><h2>${h}</h2>${action}</div>${t}</section>`,btn=(t,js,cl='')=>`<button class="${cl}" onclick="${js}">${t}</button>`,tag=(t,w=false)=>`<span class="pill ${w?'warn':''}">${t}</span>`,line=(a,b)=>`<div class=line><span>${a}</span><b>${b}</b></div>`,cards=a=>'<div class=cards>'+a.map(([h,n,f])=>`<div class=card><small>${h}</small><strong>${n}</strong><small>${f}</small></div>`).join('')+'</div>';
function csv(n,a){if(!a.length)return toast('No records to export');let b=document.createElement('a');b.href=URL.createObjectURL(new Blob(['\ufeff'+[Object.keys(a[0]),...a.map(x=>Object.values(x))].map(r=>r.map(v=>'"'+String(v).split('"').join('""')+'"').join(',')).join('\r\n')],{type:'text/csv'}));b.download=[n,company||'Group',period.slice(0,7)].join('_')+'.csv';b.click();setTimeout(()=>URL.revokeObjectURL(b.href),5000)}
function download(a=rows){csv('Payroll_NGN',a.map(x=>Object.fromEntries(Object.entries(x).map(([k,v])=>[k,typeof v=='number'&&!['paid_days','final_period'].includes(k)?(v/100).toFixed(2):v]))))}
function popup(body){$('modal').innerHTML='<div class=head><b>PayCore NG　 /　 '+fmt(period)+'</b>'+btn('Close',"$('modal').close()")+'</div><br>'+body;if(!$('modal').open)$('modal').showModal()}
const scope=x=>!company||x.company===company,issues=()=>D.issues.filter(x=>x.run.slice(2)==period.slice(0,7)&&(!company||x.run.startsWith(company))), getState=c=>store[c+period]||{stage:0,log:[],fixed:[]};
const statuses=['Draft','Calculated','HR reviewed','Approved','Locked'];
const menus={Analyst:[0,11,2,1,3,4,5,6,7,8,9,10],HR:[0,11,1,2,7,8,9,10],Finance:[0,11,2,12,4,8,9,10],Auditor:[0,11,13,2,8,9,10]}
const label={HR:'People operations',Analyst:'Payroll operations',Finance:'Finance overview',Auditor:'Audit overview'}
const menu=menus[role]
pages[0]=label[role]
pages[2]={HR:'Payroll review',Analyst:'Process payroll',Finance:'Approve payroll',Auditor:'Run history'}[role]
pages.push('Inbox','Funding','Audit evidence')
function selected(){return codes.filter(c=>!company||company===c)}
function pendingCount(){return D.desk.items.filter(t=>t.next===D.user&&(!company||t.run.startsWith(company))).length}
function tasks(){
 let result=[]
 for(let c of selected()){
  let s=getState(c),n=s.stage,t=''
  if(role==='HR') t=n===1?'Review payroll changes':!s.reviewed&&rows.some(x=>x.company===c&&x.refund_review)?'Refer tax cases':''
  if(role==='Analyst')t=n===0?'Validate register':n===3&&s.clearance==='Signed'?'Lock signed payroll':''
  if(role==='Finance')t=n===2?'Approve or return':n===3&&(!s.bank||!s.file_ref)?'Compare bank draft':''
  if(role==='Analyst'&&openIssues().some(x=>x.run.startsWith(c)))result.push([D.companies[c],'Resolve payment exceptions',btn('Open',`company='${c}';draw(8)`,'link')])
  if(role==='Auditor')t=n===4?'Inspect locked run':'Inspect pending controls'
  if(t)result.push([D.companies[c],t,btn('Open',`company='${c}';draw(${t==='Refer tax cases'?8:2})`,'link')])
 }
 return result
}
function eventLog(){
 return selected().flatMap(c=>getState(c).log.map(x=>({run:c+period.slice(0,7),time:x[0],activity:x[1]}))).sort((a,b)=>b.time.localeCompare(a.time))
}
function evidence(){
 const a=eventLog()
 return section('Control checks',line('Legacy exceptions',openIssues().length)+line('Net changes above threshold or first pay',payrollChecks().length)+line('Denied actions in this run',a.filter(x=>x.activity.includes('Denied')).length)+line('Case findings',D.desk.items.filter(x=>x.kind==='Finding'&&x.run.slice(2)===period.slice(0,7)).length))+varianceTable()+section('Evidence log · UTC',table('Run|Time|Action',a.map(x=>[x.run,x.time,safe(x.activity)])),btn('Export log',"csv('Audit',eventLog())"))
}
function funding(){
 let actual=sum(rows,'cost'),codesNow=selected(),funded=codesNow.filter(c=>D.planning[c+period.slice(0,7)]),budget=funded.reduce((n,c)=>n+D.planning[c+period.slice(0,7)].budget,0)
 let a=section('Employer cost',line('Budget coverage',funded.length+' / '+codesNow.length)+line('Payroll cost',cash(actual))+line('Entered budget',cash(budget))+line('Budget remaining',funded.length===codesNow.length?cash(budget-actual):'Incomplete')+line('Employee deductions excluding loans',cash(sum(rows,'paye')+sum(rows,'pension')+sum(rows,'nhf')))+line('Employer contributions',cash(actual-sum(rows,'gross'))))
 if(!company)return a+'<p>Select a company to enter a budget or record a remittance reference.</p>'+summary()
 let v=D.planning[key()]||{},w=getState(company)
 return a+section('Funding record',`<form onsubmit="saveBudget(event)"><label>Monthly cost budget (₦)<input id=budget type=number min=1 step=.01 required value="${v.budget?v.budget/100:''}"></label>${w.stage===4?'<label>Optional remittance reference<input id=ref placeholder="Simulation reference" maxlength=120></label>':'<p>Remittance references can be entered once payroll is locked.</p>'}<button class=main>Save record</button></form>`+line('Last remittance reference',v.reference?safe(v.reference)+' · v'+v.version:'Not recorded'))
}
async function saveBudget(e){e.preventDefault();let w=getState(company);try{await api('/plan/'+key(),{v:w.v,stage:w.stage,revision:w.revision,plan_revision:D.planning[key()]?.revision||0,budget:Math.round(+$('budget').value*100),reference:$('ref')?.value});reload('Saved funding record')}catch(e){fail(e)}}
function home(){
 let a=tasks(),w=selected().map(getState)
 const todo=section('Work queue',table('Company|Task|',a),'<small>'+a.length+' open</small>')
 if(role==='Analyst')return dashboard()+todo
 if(role==='HR'){
 let staff=Object.values(D.staff).filter(scope),inMonth=t=>t&&t.startsWith(period.slice(0,7)),moves=staff.filter(x=>inMonth(D.contracts[x.emp].hired)||inMonth(D.contracts[x.emp].last_paid))
 return metrics([['Active employees',staff.filter(x=>state(x.emp)==='Active').length,'Month end'],['New starters',staff.filter(x=>inMonth(D.contracts[x.emp].hired)).length,'Hire dates'],['Exits',staff.filter(x=>inMonth(D.contracts[x.emp].last_paid)).length,'Last paid dates'],['HR reviews',w.filter(x=>x.stage===1).length,'Payroll runs']])+todo+section('Employee movements',table('Employee|Company|Start|Last paid',moves.map(x=>[person(x.emp),D.companies[x.company],D.contracts[x.emp].hired,D.contracts[x.emp].last_paid||'—'])),btn('New request','draw(11)'))
 }
 if(role==='Finance')return metrics([['Employer cost',short(sum(rows,'cost')),'Gross plus charges'],['Net payable',short(sum(rows,'net')),'Full register'],['Approvals',w.filter(s=>s.stage===2).length,'HR reviewed'],['Awaiting bank file',w.filter(s=>s.stage===3&&(!s.bank||!s.file_ref)).length,'Approved runs']])+todo+consolidation()+summary()
 return metrics([['Open exceptions',openIssues().length,'Legacy draft'],['Net exposure',short(sum(openIssues(),'net_delta')),'Unresolved'],['Over-withholding',short(sum(rows,'refund_review')),'For review'],['Findings',D.desk.items.filter(x=>x.status==='Open').length,'All months']])+evidence()+todo
}
function queue(){return casebook(D.desk,D.user,period,company,D.staff)}

function draw(p=page){if(!menu.includes(p))p=0;sessionStorage.setItem('view-'+D.user,JSON.stringify([p,period,company])); $('print').innerHTML='';
 page=p;rows=all.filter(x=>x.period===period&&scope(x));$('side').classList.remove('open');$('co').value=company;$('month').value=period;
 $('nav').innerHTML=menu.map(i=>({0:'<label>Workspace</label>',11:'<label>Operations</label>',8:'<label>Controls</label>'}[i]||'')+btn(`<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="${paths[i]||paths[6]}"/></svg>${pages[i]}`,`draw(${i})`,p===i?'active':'')).join('');
 $('view').innerHTML=`<div class=head><div><h1>${pages[p]}</h1><p>${D.companies[company]||'Apex Group'} · ${fmt(period)} · Simulation</p></div>${btn('Inbox · '+pendingCount(),'draw(11)','main')}</div>`+[home,directory,workflow,components,statutory,loans,slips,calculator,reconcile,reports,settings,queue,funding,evidence][p]();
 caseType();if([1,6].includes(p))renderDirectory();if(p===7)calculate();if(p===3)structure();window.scrollTo(0,0)
}
function dashboard(){
 let prev=all.filter(x=>scope(x)&&x.period===months[months.indexOf(period)-1]),g=sum(rows,'gross'),n=sum(rows,'net'),a=sum(rows,'paye')+sum(rows,'pension')+sum(rows,'nhf'),v=g-n-a;
 let trend=(k)=>{let last=k?sum(prev,k):prev.length,change=((k?sum(rows,k):rows.length)/last-1)*100;return !last?'First period':`<span class=trend>${change>=0?'↗ +':'↘ '}${change.toFixed(1)}%</span> vs prior month`};
 let series=months.filter(m=>m<=period).slice(-12).map(m=>{let r=all.filter(x=>scope(x)&&x.period===m);return [m,sum(r,'gross'),sum(r,'net')]}),peak=Math.max(...series.map(r=>r[1]));
 let bars=series.map(([m,g,n])=>`<button title="${fmt(m)} · Gross ${cash(g)} · Net ${cash(n)}" onclick="period='${m}';draw()"><i style="background:#117c69;height:${g/peak*100}%"></i><i style="background:#bde77f;height:${n/peak*100}%"></i><small>${fmt(m).slice(0,3)}</small></button>`).join('');
 const dot=(c,t)=>`<span><i class=dot style="background:${c}"></i>${t}</span>`;
 let ring=`<div class=ring style="background:conic-gradient(#0c7565 0 ${100*n/g}%,#b7df78 0 ${100*(n+a)/g}%,#eba964 0)"><div><b>${(100*n/g).toFixed(1)}%</b><small>Take-home</small></div></div>`+line(dot('#0c7565','Net pay'),short(n))+line(dot('#b7df78','Tax & funds'),short(a))+line(dot('#eba964','Loan recovery'),short(v));
 let count=openIssues().length;
 return cards([['Gross payroll',short(g),trend('gross')],['Net pay',short(n),trend('net')],['Employees paid',rows.length,trend()],['Employer cost',short(sum(rows,'cost')),trend('cost')]])+
 (count?`<div class="banner warn head"><b>${count} unresolved payment exceptions · Legacy file on hold</b>${btn('Investigate →','draw(8)','link')}</div>`:'')+
 '<div class=split>'+section('Payroll trend',`<div class=legend>${dot('#117c69','Gross')}${dot('#bde77f','Net')} · Peak ${short(peak)}</div><div class=chart>${bars}</div>`,tag(series.length+' months'))+section('Gross pay breakdown',ring)+'</div>'+summary()
}
function summary(){return section('Company payroll',table('Company|Paid|Gross|Net|Stage|',codes.filter(c=>!company||company===c).map(c=>{let r=rows.filter(x=>x.company===c);return [D.companies[c],r.length,cash(sum(r,'gross')),cash(sum(r,'net')),tag(statuses[getState(c).stage]),btn('Open →',`company='${c}';draw(2)`,'link')]})))}
const person=e=>!D.staff[e].full_name?e+' · '+D.staff[e].department:`<div class=who><span class=avatar>${D.staff[e].full_name.split(' ').map(w=>w[0]).join('')}</span><div><b>${D.staff[e].full_name}</b><br><small>${e}</small></div></div>`;
function directory(){return (role==='HR'?imports():'')+section('Employee directory',`<p>All profiles for the selected company. Employment status is shown at month end.</p><div class=tools><input id="query" placeholder="Search name, ID or department" size=32 oninput="renderDirectory()"><select id=dept onchange="renderDirectory()">${opts([['','All departments'],...[...new Set(Object.values(D.staff).map(e=>e.department))].map(d=>[d,d])])}</select></div><div id=list></div>`)}
function state(e){let c=D.contracts[e],m=period.slice(0,7);return c.hired.slice(0,7)>m?'Future hire':c.last_paid&&c.last_paid.slice(0,7)<=m?'Exited':'Active'}
function renderDirectory(index=0){
 let a=Object.values(D.staff).filter(e=>scope(e)&&([e.emp,e.full_name,e.department].join(' ').toLowerCase().includes($('query').value.trim().toLowerCase()))&&(!($('dept')?.value)||$('dept').value==e.department)&&(page!==6||rows.some(r=>r.emp===e.emp)));
 $('list').innerHTML=`<div class=head><small>${a.length} records</small><div>${index?btn('Previous',`renderDirectory(${index-1})`):''} ${a.length>(index+1)*15?btn('Next',`renderDirectory(${index+1})`):''}</div></div>`+table('Employee|Company|Department|Status|Net pay|',a.slice(index*15,index*15+15).map(e=>{let x=rows.find(r=>r.emp==e.emp);return [person(e.emp),D.companies[e.company],e.department,tag(state(e.emp),state(e.emp)!=='Active'),x?cash(x.net):'—',btn(page===6?'View slip':'Profile',`profile('${e.emp}')`,'link')]}))
}
function sheet(x){
 const savedName=getState(x.company).statement_names?.[x.emp]
 const identity=savedName?'<div><b>'+safe(savedName)+'</b><br><small>'+x.emp+'</small></div>':person(x.emp)
 return `<article class=sheet><h2>${D.companies[x.company]} · ${fmt(x.period)}</h2><p>Draft payslip · Synthetic · ${x.paid_days} paid days</p><br>${identity}<br>`+['basic','housing','transport','extra','bonus','commission','overtime','arrears','gross','pension','nhf','paye','recovery','net','employer_pension','nsitf','itf_accrual','cost','refund_review'].filter(k=>x[k]).map(k=>line(({net:'Take-home pay',paye:'PAYE',nhf:'NHF',nsitf:'NSITF',cost:'Total employer cost',employer_pension:'Employer pension',itf_accrual:'ITF accrual',refund_review:'For review only • possible excess'})[k]||k[0].toUpperCase()+k.slice(1),cash(x[k]))).join('')+'<p>Employer charges do not reduce net pay. No payment authorised.</p></article>'}
function profile(e){if(role==='HR'){let s=D.staff[e],c=D.contracts[e],x=rows.find(x=>x.emp===e);return popup(person(e)+line('Contract',c.kind)+line('Grade',s.grade)+line('Start',c.hired)+line('Last paid',c.last_paid||'Active')+line('Basic pay',x?cash(x.basic):'—'))}let r=rows.find(x=>x.emp===e),c=D.contracts[e],s=D.staff[e];popup((page===1?person(e)+line('Contract',c.kind)+line('Hire date',c.hired)+line('Last paid date',c.last_paid||'Open')+line('Grade / residence',s.grade+' / '+s.residence)+'<br>':'')+(r?sheet(r)+'<a target="_blank" href="/pdf/'+e+'/'+period.slice(0,7)+'">Open PDF</a>　'+btn('Print / Save PDF',`printRows(['${e}'])`,'main'):'No payroll this month.'))}
function printRows(ids){if($('modal').open)$('modal').close();$('print').innerHTML=rows.filter(r=>!ids||ids.includes(r.emp)).map(sheet).join('');window.print()}
function slips(){return section('Monthly payslips','<p>Print a single statement or save the selected payroll as one PDF.</p><div class=tools><input id=query placeholder="Find employee" oninput="renderDirectory()">'+btn('Print all '+rows.length,'printRows()')+'</div><div id=list></div>')}
function openIssues(){return issues().filter(i=>!getState(i.run.slice(0,2)).fixed.includes(i.row))}
function needsReason(prior,current){return !prior||Math.abs(current-prior)*10>prior}
function payrollChecks(){
 const before=new Map(all.filter(x=>x.period===months[months.indexOf(period)-1]).map(r=>[r.emp,r.net]));
 return rows.filter(r=>needsReason(before.get(r.emp),r.net)).map(r=>({emp:r.emp,previous:before.get(r.emp)||0,net:r.net,reason:!before.has(r.emp)?'First payment in dataset':r.paid_days<new Date(+period.slice(0,4),+period.slice(5,7),0).getDate()?'Partial pay period':r.bonus?'Bonus included':r.arrears?'Arrears included':'Check components'}))
}
function varianceTable(){const a=payrollChecks();return '<details><summary>'+a.length+' net pay changes to review</summary><p>First payments or changes above 10%. Labels are review clues. Confirm the underlying cause before approval.</p>'+table('ID|Prior net|Current net|Review clue',a.map(r=>[r.emp,cash(r.previous),cash(r.net),r.reason]))+'</details>'}
function approvedOnly(){
 const a=summaryRows(),yes=a.filter(r=>getState(codes.find(c=>D.companies[c]===r.company)).stage>=3)
 return {approved:yes,missing:a.filter(x=>!yes.includes(x)).map(x=>x.company)}
}
function consolidation(){
 let {approved,missing}=approvedOnly()
 return section('Approved consolidation',line('Net pay • approved or locked only',cash(approved.reduce((s,x)=>s+Math.round(x.net*100),0)))+'<p>Excluded pending companies • '+(missing.join(', ')||'None')+'</p>',btn('Export approved only',"csv('Approved_NGN',approvedOnly().approved)"))
}
function remedy(x){return {'Duplicate':'Omit repeated row','Net mismatch':'Restore original net','Gross mismatch':'Restore gross','Invalid token':'Restore demo token'}[x.issue]}
function reconcile(){
 let a=issues(),b=openIssues(),rr=rows.filter(x=>x.refund_review);
 return section('Payment file · December 2026',`<p>The legacy file is compared with its original approved register. Record the proposed correction for each row. The original extract stays unchanged.</p>`+(period!=='2026-12-01'?btn('Open December case',"period='2026-12-01';draw()")+
 '<p>No staged file for this period.</p>':line('Unresolved exposure',cash(sum(b,'net_delta')))+table('Row|Employee|Finding|Excess net|Resolution',a.map(x=>[x.row,x.emp,x.issue,cash(x.net_delta),b.includes(x)?role!=='Analyst'?tag('Await analyst',true):btn(remedy(x),`resolve(${D.issues.indexOf(x)})`):tag('Recorded')]))),btn('Export open issues',`csv('Open_issues_kobo',openIssues())`))+
 section('Withholding review',`<p>Check September and October 2026 for departures. No automatic refunds.</p><div class=tools>${['09','10'].map(m=>btn('2026-'+m,`period='2026-${m}-01';draw()`)).join('')}</div>`+table('Employee|Company|Possible excess',rr.map(x=>[person(x.emp),D.companies[x.company],cash(x.refund_review)]))+(rr.length?(company?(getState(company).reviewed?tag('Referred for review'):role!=='HR'?tag('Await HR'):btn('Record referral','acknowledge()')):'Select a company to acknowledge.'):''))}
function loans(){
 let a=D.loans.filter(l=>scope(D.staff[l.emp])&&l.first_due<=period).map(l=>{let p=D.payments.filter(x=>x.loan===l.loan_id&&x.run.slice(2)<=period.slice(0,7));return {employee:l.emp,type:l.kind,principal:l.principal,paid:sum(p,'amount'),balance:l.principal-sum(p,'amount')}})
 return cards([['Facilities',a.length,'Due by this month'],['Principal',short(sum(a,'principal')),'Cumulative'],['Recovered',short(sum(a,'paid')),'Cumulative'],['Outstanding',short(sum(a,'balance')),'Period end']])+section('Loan ledger',table('Employee|Type|Principal|Recovered|Balance|Status',a.sort((a,b)=>b.balance-a.balance).map(l=>[person(l.employee),l.type,cash(+l.principal),cash(l.paid),cash(l.balance),l.balance?state(l.employee)==='Exited'?tag('Exited · review',true):tag('Open'):tag('Settled')])),btn('Export ledger',`exportLoans()`))
}
function exportLoans(){csv('Loans_NGN',D.loans.filter(l=>scope(D.staff[l.emp])&&l.first_due<=period).map(l=>{let paid=sum(D.payments.filter(x=>x.loan===l.loan_id&&x.run.slice(2)<=period.slice(0,7)),'amount');return {employee:l.emp,type:l.kind,principal:l.principal/100,paid:paid/100,balance:(l.principal-paid)/100}}))}
const funds=['paye','pension','nhf','employer_pension','nsitf','itf_accrual'];
function statutory(){return section('Contribution schedules',table('Item|Funded by|Monthly total|',funds.map((k,i)=>[['PAYE','Pension','NHF','Pension','NSITF','ITF accrual'][i],i<3?'Employee':'Employer',cash(sum(rows,k)),btn('Export schedule',`schedule('${k}')`,'link')]))+'<p>Modelled contributions only. ITF is accrued monthly. See Settings for scope.</p>')+section('Contribution detail',table('Employee|PAYE|Pension|NHF|Employer pension|NSITF|ITF',rows.map(x=>[person(x.emp),...funds.map(k=>cash(x[k]))])))}
function schedule(k){csv(k,rows.map(x=>({run:x.run,emp:x.emp,component:k,amount_ngn:x[k]/100})))}
const keys=['basic','housing','transport','extra','bonus','commission','overtime','arrears'];
function components(){return '<div class=cols>'+section('Earnings mix',keys.map(k=>line(k.toUpperCase(),cash(sum(rows,k)))).join(''))+section('Salary structure sandbox',`<p>Preview an allocation without changing the historical register.</p><form onsubmit="event.preventDefault();structure()"><label>Monthly total (₦)<input id=salary type=number min=1 max=100000000 value=450000 required></label>${keys.slice(0,4).map((k,i)=>`<label>${k.toUpperCase()} %<input id="pct${i}" type=number min=0 max=100 value="${[50,25,15,10][i]}" required></label>`).join('')}<button class=main>Preview split</button></form><div id=split></div>`)+'</div>'}
function structure(){let a=[0,1,2,3].map(i=>+$('pct'+i).value);$('split').innerHTML=a.reduce((s,x)=>s+x,0)!==100?'Percentages must total 100.':a.map((v,i)=>line(keys[i],cash(v*+$('salary').value))).join('')}
function quote(g,y,r,nh){
 let pension=Math.round(g*.08),nhf=nh?Math.round(g*.025):0,base=12*(g-pension-nhf);
 let relief=y===2025?Math.max(20000000,Math.round(base/100))+Math.round(base/5):Math.min(50000000,Math.round(r/5)),left=Math.max(0,base-relief),t=0;
 for(let [w,rate] of D.policy[y]){let part=w?Math.min(left,w*100):left;t+=part*rate;left-=part}
 let paye=Math.round(Math.max(Math.round(t/100),y===2025?Math.round(base/100):0)/12);
 return {gross:g,pension,nhf,paye,net:g-pension-nhf-paye}
}
function gross(target,y,r,nh){let l=0,h=target/50+1;while(l<h){let m=Math.floor((l+h)/2);if(quote(m*100,y,r,nh).net<target)l=m+1;else h=m}return quote(l*100,y,r,nh)}
function calculator(){return '<div class=cols>'+section('Offer simulator',`<form onsubmit="event.preventDefault();calculate()"><label>Calculation<select id=mode><option value=g>Gross to net</option><option value=n>Target net to gross</option></select></label><label>Monthly amount (₦)<input id=amt type=number required min=150000 max=100000000 value=500000></label><label>Eligible annual rent (₦)<input id=rent type=number required min=0 max=100000000 value=0></label><p><input id=nh type=checkbox> Include employee NHF</p><br><button class=main>Compare tax years</button></form>`)+section('Monthly comparison','<div id=result></div><p>Constant full-year pay, fully pensionable. Excludes loan recovery and one-off payments. Simulated figures only.</p>')+'</div>'}
function calculate(){let q=[2025,2026].map(y=>($('mode').value==='n'?gross:quote)(+$('amt').value*100,y,+$('rent').value*100,$('nh').checked));$('result').innerHTML=table('Amount|2025|2026',Object.keys(q[0]).map(k=>[k.toUpperCase(),...q.map(r=>cash(r[k]))]))}
function summaryRows(){return codes.filter(c=>!company||c===company).map(c=>{let a=rows.filter(x=>x.company===c);return {company:D.companies[c],period,paid:a.length,gross:sum(a,'gross')/100,net:sum(a,'net')/100,cost:sum(a,'cost')/100}})}
function journal(){let a=[];for(let r of summaryRows()){let b=rows.filter(x=>D.companies[x.company]===r.company);for(let k of ['gross','net','recovery',...funds]){let amt=sum(b,k)/100,entry={company:r.company,period,account:k};if(['gross',...funds.slice(3)].includes(k))a.push({...entry,account:k+'_expense',debit:amt,credit:0});if(k!=='gross')a.push({...entry,debit:0,credit:amt})}}return a}
function reports(){return consolidation()+section('Monthly exports · NGN',table('Report|Scope|Download',[['Company summary','Current filters',"csv('Summary',summaryRows())"],['Payroll register',rows.length+' statements','download()'],...(role==='HR'?[]:[['Double-entry journal','Debit and credit',"csv('Journal',journal())"]]),['Approval history','Selected period',"csv('Activity',codes.filter(c=>!company||company===c).flatMap(c=>getState(c).log.map(l=>({company:c,time:l[0],event:l[1]}))))"]].map(([t,s,fn])=>[t,s,btn('↓ CSV',fn)])))+summary()}
function settings(){return section('Signed in as '+D.user,line('Role',role)+line('Authorised companies',codes.length)+line('Session duration','45 minutes')+'<p>Local synthetic pilot. Switch accounts by signing out. Reload to see changes made in a different browser. Salary revisions affect the selected month only.</p>')+section('Pilot rates',line('Employee / employer pension','8% / 10%')+line('Elected NHF','2.5%')+line('NSITF / ITF accrual','1% / 1%')+'<p>Estimates only. No tax filing or bank transfer. All five demo companies are outside free trade zones.</p>')}
function imports(){return section('Staff import',`<p>Update existing demo profiles using CSV or Excel. Company and staff ID identify each employee. Payroll terms are unchanged.</p><div class=tools><a href="/template">Download CSV template</a><input id=roster type=file onchange="$('preview').innerHTML=''"  accept=".csv,.xlsx"><button onclick="preview()">Preview changes</button></div><div id=preview></div>`)}
async function encoded(id){
 const f=$(id).files[0];if(!f||f.size>2000000)throw Error('Choose a CSV or XLSX up to 2 MB')
 let bytes=new Uint8Array(await f.arrayBuffer()),s=''
 for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.slice(i,i+8192))
 return btoa(s)
}
async function preview(confirm){
 try{let file=await encoded('roster'),a=await api('/import',{file,confirm})
 if(a.batch)return reload('Saved batch '+a.batch)
 $('preview').innerHTML=line('Validated profiles',a.total)+table('ID|Name|Department',a.preview.map(r=>[r.emp,r.full_name,r.department]))+btn('Commit batch',`preview('${a.signature}')`,'main')
 }catch(e){toast(e.message)}
}
const key=()=>company+period.slice(0,7)
function workflow(){
 if(!company)return '<p class="banner warn">Open a company below to inspect a payroll run.</p>'+consolidation()+summary()
 let w=getState(company),s=w.stage,control='',id=key(),next=['Analyst','HR','Finance','Analyst'][s]
 if(next===role&&!(s===3&&w.clearance!=='Signed')){
 if(s===1)control+='<p><input id=itf type=checkbox> I reviewed the non-zone ITF assessment and headcount.</p>'
 control+=`<div class=tools><input id=note placeholder="Reason or review reference" size=32 maxlength=140>${btn(['Validate payroll','Confirm HR review','Approve','Lock payroll'][s],"change('advance')",'main')} ${[1,2].includes(s)?btn('Return to draft',"change('return')"):''}</div>`
 }else if(s===3&&w.clearance!=='Signed')control='<p>Next action · '+(w.clearance==='Matched'?'Independent payment review':w.clearance==='Checked'?'Signatory decision':'Finance bank comparison')+'</p>'
 else if(next)control='<p>Next reviewer · '+next+'</p>'
 if(role==='HR')control+=`<details><summary>${s===4?'Create linked correction':'Revise monthly basic pay'}</summary><p>Recalculate this month only. Any revision resets approvals. After lock, this pilot supports positive differences only. Route reductions for separate recovery review.</p><div class=tools><select id=person>${opts(rows.map(x=>[x.emp,x.emp+' · '+D.staff[x.emp].full_name]))}</select><input id=basic type=number placeholder="New basic pay (NGN)"><input id=why placeholder="Reason for change">${btn('Create version',`change('${s===4?'correct':'edit'}')`)}</div></details>`
 if(s>=3&&['Analyst','Finance'].includes(role))control+=`<div class=tools><a href="/schedule/${id}/${w.v}">Approved control schedule · v${w.v}</a></div>`
 if(s===3&&role==='Finance'&&w.clearance==='Returned')control+='<p class="banner warn">Returned for correction. '+safe(w.return_note||'Check version history for the reason.')+'</p>'
 if(s===3&&role==='Finance'&&w.bank&&w.file_ref)control+='<p class="banner warn">File '+w.file_ref+' · '+w.clearance+'. A successful replacement resets its review and signature.</p>'
 if(s===3&&role==='Finance')control+='<p>Compare an independently prepared bank draft with the approved version. Upload CSV or XLSX in the control schedule format.</p><div class=tools><input type=file id=bank accept=".csv,.xlsx"><button onclick="uploadBank()">Compare bank draft</button></div>'
 return section(id+' · v'+w.v+(w.parent?' linked to v'+w.parent:''),line('Net pay',cash(sum(rows,'net')))+line('Bank comparison',w.clearance||(w.bank?(s===4?'Recorded on earlier version':'Re-upload for review'):'Pending'))+line('ITF • '+w.itfInfo.eligible.toString().replace('true','eligible').replace('false','review')+' • '+rows.length+' paid',cash(w.itfInfo.accrual))+line('Legacy items pending',openIssues().length)+line('Possible excess',cash(sum(rows,'refund_review')))+btn('Open reconciliation','draw(8)','link')+control,tag(statuses[s]))+varianceTable()+section('Version history',Array.from({length:w.v},(_,i)=>btn('View v'+(i+1),'historyView('+(i+1)+')')).join(' ')+w.log.slice().reverse().map(x=>line(safe(x[0]),safe(x[1]))).join(''))+section('Working register',table('Employee|Gross|Tax|Net',rows.map(x=>[person(x.emp),cash(x.gross),cash(x.paye),cash(x.net)])))
}
function reload(msg){sendMsg(msg)}
async function historyView(v){try{let a=await api('/history/'+key()+'/'+v);popup('<h2>Version '+v+' · '+statuses[a.stage]+'</h2>'+table('ID|Gross|Net',a.rows.map(x=>[x.emp,cash(x.gross),cash(x.net)])))}catch(e){toast(e.message)}}
async function change(op,c=company,row){
 const w=getState(c)
 try{let a=await api('/run/'+c+period.slice(0,7),{op,row,v:w.v,stage:w.stage,revision:w.revision,note:$(['correct','edit'].includes(op)?'why':'note')?.value||'',emp:$('person')?.value,basic:Math.round(Number($('basic')?.value)*100),itf:$('itf')?.checked})
 reload('Saved v'+a.v+' · '+statuses[a.stage])}catch(e){toast(e.message)}
}
function resolve(i){let r=D.issues[i];change('fix',r.run.slice(0,2),r.row)}
function acknowledge(){change('refer')}
async function uploadBank(){try{let w=getState(company);if(w.bank&&w.file_ref&&!confirm('Replace this bank file and restart its approval process?'))return;let r=await api('/bank/'+key(),{file:await encoded('bank'),stage:w.stage,v:w.v,revision:w.revision});reload(r.message)}catch(e){toast(e.message)}}
