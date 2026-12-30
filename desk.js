const el=id=>document.getElementById(id), ng=x=>'₦'+(x/100).toLocaleString('en-NG',{minimumFractionDigits:2,maximumFractionDigits:2})
const safe=t=>String(t).replace(/[&<>"']/g,x=>'&#'+x.charCodeAt(0)+';')
const names={payroll:'Payroll',hr:'HR',finance:'Finance',checker:'Payment reviewer',signer:'Signatory',hrlead:'HR manager',audit:'Internal audit'}
const roleLabel=u=>names[u]||'Employee'
function surface(h,body,cta=''){return '<section><div class=head><h2>'+h+'</h2>'+cta+'</div>'+body+'</section>'}
function pair(a,b){return '<div class=line><span>'+a+'</span><b>'+b+'</b></div>'}
function metrics(items){return '<div class=cards>'+items.map(([h,n,f])=>'<div class=card><small>'+h+'</small><strong>'+n+'</strong><small>'+f+'</small></div>').join('')+'</div>'}
function sendMsg(text){sessionStorage.setItem('notice',text);location.reload()}
function fail(e){let x=el('toast');x.textContent=e.message;setTimeout(()=>x.textContent='',4800)}
function notice(){let t=sessionStorage.getItem('notice');if(t){fail({message:t});sessionStorage.removeItem('notice')}}
function casebook(desk,user,period,company,staff){
 const a=desk.items.filter(t=>!company||t.run.startsWith(company)),mine=a.filter(x=>x.next===user)
 const items=[...mine,...a.filter(x=>x.next!==user)]
 let newCase=''
 if(desk.create.length){
 let personal=!names[user],people=Object.values(staff).filter(x=>!company||x.company===company)
 newCase=surface('New request',`<form onsubmit="submitCase(event,'${period.slice(0,7)}')"><div class=fields>
 <label>Request type<select id=reqKind onchange="caseType()">${desk.create.map(x=>'<option>'+x+'</option>').join('')}</select></label>
 <label id=subject>Employee<select id=reqEmp>${people.map(x=>'<option value="'+x.emp+'">'+x.emp+' · '+safe(x.full_name||x.department)+'</option>').join('')}</select></label>
 <label id=onCo>Hiring company<select id=newCompany>${Object.entries(window.D?.companies||{}).filter(([c])=>!company||company===c).map(([c,t])=>'<option value="'+c+'">'+t+'</option>').join('')}</select></label>
 <label id=amountBox>Amount (₦)<input type=number min=1 max=100000000 step=.01 id=reqAmount></label></div>
 <label>Details · ${period.slice(0,7)}<input id=reqText minlength=5 maxlength=180 required placeholder="Describe the request or give a reference"></label>
 <button class=main>Submit request</button></form><p>Decisions are recorded here. ${personal?'Advances require HR and Finance approval.':'Use the payroll run for pay revisions.'} Requests do not automatically change employment records or move funds.</p>`)
 }
 return newCase+surface('Inbox & history',`<p>All periods · ${mine.length} awaiting your action</p>`+items.map(t=>`<article class=ticket><div class=head><b>#${t.id}　${safe(t.kind)} · ${t.emp} ${t.amount?ng(t.amount):''}</b><span class="pill ${t.next===user?'warn':''}">${t.next?'With '+roleLabel(t.next):t.status}</span></div><small>${t.run} · From ${roleLabel(t.owner)}</small><p>${safe(t.detail)}</p>${t.history.map(h=>'<p><small>'+safe(h)+'</small></p>').join('')}${t.next===user?decisionButtons('request',t.id,t.kind==='Pay query'?'Resolve':'Accept'):''}</article>`).join('')+(items.length?'':'<p>No requests for this account yet.</p>'))
}
function caseType(){
 if(!el('reqKind'))return
 let kind=el('reqKind').value
 el('onCo').style.display=kind==='Onboarding'?'grid':'none'
 el('subject').style.display=kind==='Onboarding'?'none':'grid'
 el('amountBox').style.display=kind==='Advance'?'grid':'none'
 el('reqAmount').disabled=kind!=='Advance'
 el('reqAmount').required=kind==='Advance'
}
async function submitCase(e,m){
 e.preventDefault()
 let emp=el('reqEmp').value,kind=el('reqKind').value,run=(kind==='Onboarding'?el('newCompany').value:emp.slice(0,2))+m
 const form=e.target
 if(form.dataset.pending)return
 form.dataset.pending='yes'
 const button=form.querySelector('button.main')
 button.disabled=true
 if(!form.dataset.ticket)form.dataset.ticket=Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-')
 try{let res=await api('/request',{emp,kind,run,request_id:form.dataset.ticket,detail:el('reqText').value,amount:Math.round(+el('reqAmount').value*100)});sendMsg('Request #'+res.id+' submitted')}catch(e){delete form.dataset.pending;button.disabled=false;fail(e)}
}
function decisionButtons(type,id,label){return `<div class=tools><input id="memo${id}" placeholder="Decision reason or reference" maxlength=150><button class=main onclick="decide('${type}','${id}','accept')">${label}</button><button onclick="decide('${type}','${id}','decline')">Decline</button></div>`}
let bankReview={}
async function decide(type,id,decision){
 const x=bankReview[id]||{}
 try{let r=await api(type==='request'?'/decision/'+id:'/clear/'+id,{note:el('memo'+id).value,decision,ref:x.ref,v:x.v});sendMsg(r.status)}catch(e){fail(e)}
}
const specialist={
 hrlead:{label:'HR manager',title:'People decisions',nav:['People decisions','Personnel changes','Document reviews','Case history'],intro:'Review employee changes and check the evidence behind each request.',color:'#564482',pale:'#ede8fa'},
 checker:{label:'Payment reviewer',title:'Payment verification',nav:['Payment verification','Inspect payment lines','Review history'],intro:'Compare individual payments with the approved schedule before sending a file for signature.',color:'#115b80',pale:'#e1f2fd'},
 signer:{label:'Signatory',title:'Payment authorisation',nav:['Payment authorisation','Sign-off register'],intro:'Review the payment total and independent assessment before authorising a payroll lock.',color:'#854518',pale:'#fbeddb'}
}
function miniAction(title,n){return '<button class="go" onclick="specialPage('+n+')">'+title+' →</button>'}
function emptyPanel(heading,detail){
 return '<div class="waiting"><b>'+heading+'</b><p>'+detail+'</p></div>'
}
function managerPage(d,i){
 const open=d.items.filter(x=>x.next==='hrlead'),docs=open.filter(x=>x.kind==='Document check'),people=open.filter(x=>x.kind!=='Document check'),waiting=d.items.filter(x=>x.status==='Open'&&x.next!=='hrlead'),closed=d.items.filter(x=>x.status!=='Open')
 const list=(a,none,explain)=>a.length?a.map(t=>`<article class=ticket><div class=head><b>#${t.id} · ${safe(t.kind)}</b><span class=pill>${t.next?roleLabel(t.next):t.status}</span></div>
 <h2>${safe(t.person||'New starter')}</h2><small>${safe(d.companies[t.run.slice(0,2)])} · ${t.run.slice(2)} · ${t.emp}</small><p>${safe(t.detail)}</p>
 ${t.history.map(x=>'<p><small>'+safe(x)+'</small></p>').join('')}${t.next==='hrlead'?decisionButtons('request',t.id,'Approve request'):''}</article>`).join(''):emptyPanel(none,explain)
 if(i===1)return surface('Employee movements',list(people,'No changes awaiting your decision','HR submits an onboarding, transfer, exit or promotion request. Payroll reviews it before it reaches you.'))+surface('Still with Payroll',list(waiting,'No pending reviews','Submitted personnel cases will appear here.'))
 if(i===2)return surface('Document evidence',list(docs,'No document checks pending','HR can send a Document check from the Inbox. Review the reference in the request before deciding.'))
 if(i===3)return surface('Completed personnel cases',list(closed,'No closed cases','Your decisions and earlier declines are retained in the case history.'))
 return metrics([['For my approval',open.length,'Personnel and documents'],['With Payroll',waiting.length,'Before final review'],['Document checks',docs.length,'Direct from HR'],['Closed cases',closed.length,'Approved or declined']])+
 '<div class=cols>'+surface('Employee changes',pair('Onboarding',people.filter(x=>x.kind==='Onboarding').length)+pair('Promotions',people.filter(x=>x.kind==='Promotion').length)+pair('Transfers and exits',people.filter(x=>['Transfer','Exit'].includes(x.kind)).length)+miniAction('Review changes',1))+
 surface('Documentation',pair('Evidence to verify',docs.length)+'<p>HR sends document checks directly to you. Your decision records the review without changing employee pay.</p>'+miniAction('Review documents',2))+'</div>'+
 surface('Latest requests',list(open.slice(0,3),'Your approval list is clear','Switch to HR and submit a document check, or send a personnel change through Payroll.'))
}
function reviewHistory(d,u){
 return surface(u==='checker'?'Your verification decisions':'Your signature decisions',d.history.length?d.history.map(x=>'<article class=ticket><b>'+safe(x.company)+' · '+x.run.slice(2)+'</b><p>'+safe(x.action)+'</p><small>'+x.at+' UTC</small></article>').join(''):emptyPanel('No decisions recorded','Decisions, including returns, will appear here with the file reference and time.'))
}
function checkerPage(d,i){
 if(i===2)return reviewHistory(d,'checker')
 const a=d.bank, lines=a.reduce((n,x)=>n+x.count,0), no=emptyPanel('No matched files to check','Finance must approve a payroll and match a bank draft. Only then can you inspect the payment lines.')
 if(i===0)return metrics([['Files to verify',a.length,'Matched by Finance'],['Payment lines',lines,'Individual recipients'],['Total to review',ng(a.reduce((n,x)=>n+x.total,0)),'Matched schedules']])+
 surface('Bank files awaiting verification',a.length?a.map(x=>pair(safe(x.company)+' · '+x.k.slice(2)+' · v'+x.v,x.count+' lines · '+ng(x.total))).join(''):no,miniAction('Inspect lines',1))+
 surface('Review checklist',pair('1. File identity','Company, month and version')+pair('2. Recipient check','Employee IDs and payment values')+pair('3. Decision','Confirm or return to Finance'))
 return surface('Line-by-line verification',a.length?a.map(x=>`<article class=ticket><div class=head><h2>${safe(x.company)} · ${x.k.slice(2)}</h2><span class=pill>Matched · v${x.v}</span></div>
 <p>File ${x.ref} · ${x.delta?'Correction':'Monthly schedule'} · ${x.count} recipients</p>
 <div class=scroll><table><thead><tr><th>Employee</th><th>Approved</th><th>Matched draft</th></tr></thead><tbody>${Object.entries(x.entries).map(([e,v])=>'<tr><td>'+e+'</td><td>'+ng(v)+'</td><td>'+(e in x.draft?ng(x.draft[e]):'Not retained')+'</td></tr>').join('')}</tbody></table></div>
 ${pair('Schedule total',ng(x.total))}${Object.keys(x.draft).length?decisionButtons('clear',x.k,'Confirm review'):'<p class="banner warn">This earlier file has no saved draft lines. Ask Finance to upload it again before confirming.</p>'}</article>`).join(''):no)
}
function signerPage(d,i){
 if(i===1)return reviewHistory(d,'signer')
 const a=d.bank
 return '<section class=mandate><span class=eyebrow>Value awaiting signature</span><h1>'+ng(a.reduce((n,x)=>n+x.total,0))+'</h1><p>'+a.length+' reviewed files · Only independently checked schedules appear here.</p></section>'+
 surface('Authorisation desk',a.length?a.map(x=>`<article class=ticket><div class=head><h2>${safe(x.company)} · ${x.k.slice(2)}</h2><span class=pill>Independently checked</span></div>
 ${pair('File reference',x.ref)+pair('Version','v'+x.v+(x.delta?' · Correction':''))+pair('Payment count',x.count)+pair('Total to authorise',ng(x.total))}
 <div class=waiting><b>Reviewer decision · ${x.checked_at?x.checked_at+' UTC':'Earlier version'}</b><p>${safe(x.review||'Review recorded before this update. Verify the reference with Finance.')}</p></div>
 <p>Signing allows Payroll to lock this version. No funds are transferred.</p>${decisionButtons('clear',x.k,'Sign schedule')}</article>`).join(''):emptyPanel('No schedules awaiting signature','The payment reviewer must confirm the file first. Returned or replaced files must pass review again.'))+
 surface('Previous decisions',pair('Recorded signatures',d.history.filter(x=>x.action.includes(' Signed ')).length)+miniAction('Open sign-off register',1))
}
function specialistHome(m,d){
 const user=m.user,config=specialist[user],key='special-'+user
 document.body.classList.remove('signedOut')
 document.body.classList.add('special')
 document.body.style.setProperty('--tone',config.color)
 document.body.style.setProperty('--tint',config.pale)
 el('exit').textContent='Sign out'
 el('co').hidden=true;el('month').hidden=true
 document.querySelector('header .tab').textContent='PayCore NG　 /　 '+config.label+'　 /　 '+user
 bankReview=Object.fromEntries((d.bank||[]).map(x=>[x.k,x]))
 window.specialPage=function(i){
 if(!config.nav[i])i=0
 sessionStorage.setItem(key,i)
 el('side').classList.remove('open')
 el('nav').innerHTML='<label>'+config.label+'</label>'+config.nav.map((n,j)=>'<button class="'+(i===j?'active':'')+'" onclick="specialPage('+j+')">'+n+'</button>').join('')+'<button onclick="location.reload()">Refresh</button>'
 el('view').innerHTML='<div class=eyebrow>'+config.label+'　 /　 '+user+'</div><h1>'+config.nav[i]+'</h1><p>'+config.intro+'</p>'+(user==='hrlead'?managerPage(d,i):user==='checker'?checkerPage(d,i):signerPage(d,i))
 window.scrollTo(0,0)
 }
 specialPage(Number(sessionStorage.getItem(key)||0));notice()
}
function limited(m,d){
 if(specialist[m.user])return specialistHome(m,d)
 let u=m.user,employee=true,idx=0,r=d.rows||[],menu=['My pay','Statements','Pension & tax','My profile','Requests']
 document.body.classList.remove('signedOut')
 el('exit').textContent=roleLabel(u)+' · Sign out'
 el('co').style.display='none'
 el('month').style.display=employee?'':'none'
 el('month').innerHTML=r.slice().reverse().map(x=>'<option>'+x.period.slice(0,7)+'</option>').join('')
 document.querySelector('header .tab').textContent=employee?d.company:roleLabel(u)
 el('month').onchange=()=>drawSelf(idx)
 function drawSelf(i){
 idx=i;sessionStorage.setItem('personal-'+u,i);sessionStorage.setItem('period-'+u,el('month').value);el('side').classList.remove('open')
 el('nav').innerHTML='<label>'+roleLabel(u)+'</label>'+menu.map((name,n)=>`<button data-i="${n}" class="${n===i?'active':''}">${name}</button>`).join('')+'<button onclick="location.reload()">Refresh</button>'
 el('nav').querySelectorAll('[data-i]').forEach(b=>b.onclick=()=>drawSelf(+b.dataset.i))
 let h=menu[i],body=''
 if(employee){
 const month=el('month').value,x=r.find(a=>a.period.startsWith(month)),p=d.profile,ytd=r.filter(a=>a.period.slice(0,4)===month.slice(0,4)&&a.period<=x.period),total=k=>ytd.reduce((n,t)=>n+t[k],0),pdf=t=>`<a href="/pdf/${p.emp}/${t}" target="_blank">Open PDF ↗</a>`
 const owing=d.loans.filter(a=>a.first_due<=x.period).reduce((n,a)=>n+a.principal,0)-d.payments.filter(a=>a.run.slice(2)<=month).reduce((n,a)=>n+a.amount,0)
 h=i?h:'Welcome, '+safe(p.full_name.split(' ')[0])
 if(i===0)body=metrics([['Take-home pay',ng(x.net),month],['Gross pay',ng(x.gross),x.paid_days+' paid days'],['Year-to-date net',ng(total('net')),ytd.length+' months'],['Loan balance',ng(owing),'At month end']])+ '<div class=cols>'+surface('This month',pair('Gross',ng(x.gross))+pair('Pension',ng(x.pension))+pair('PAYE',ng(x.paye))+pair('NHF',ng(x.nhf))+pair('Loan recovery',ng(x.recovery))+pair('Take-home',ng(x.net)),pdf(month))+surface('Recent net pay',r.filter(t=>t.period<=x.period).slice(-6).reverse().map(t=>pair(t.period.slice(0,7),ng(t.net))).join(''))+'</div>'
 if(i===1)body=surface('Payslip history',r.slice().reverse().map(t=>pair(t.period.slice(0,7)+' · '+ng(t.net),pdf(t.period.slice(0,7)))).join(''))
 if(i===2)body=surface('Year to date through '+month,pair('Gross earnings',ng(total('gross')))+pair('PAYE',ng(total('paye')))+pair('Employee pension',ng(total('pension')))+pair('Employer pension',ng(total('employer_pension')))+pair('Housing fund',ng(total('nhf')))+pair('Loan repayments',ng(total('recovery'))))
 if(i===3)body=surface(safe(p.full_name),pair('Staff ID',p.emp)+pair('Employer',d.company)+pair('Department',safe(p.department))+pair('Grade',p.grade)+pair('Residence',safe(p.residence))+pair('Start date',d.contract.hired))
 if(i===4)body=casebook(d,u,x.period,p.company,{[p.emp]:p})
 }
 el('view').innerHTML='<div class=head><div><h1>'+h+'</h1><p>Synthetic demonstration · '+u.toUpperCase()+'</p></div>'+(employee?'<button id=mine>My requests ('+d.items.length+')</button>':'')+'</div>'+body
 if(employee)el('mine').onclick=()=>drawSelf(4)
 caseType()
 }
 const prev=sessionStorage.getItem('period-'+u)
 if(prev&&r.some(x=>x.period.startsWith(prev)))el('month').value=prev
 drawSelf(Number(sessionStorage.getItem('personal-'+u)||0));notice()
}
