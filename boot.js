let activeUser=''
document.addEventListener('keydown',e=>{if(e.key==='Escape')el('side').classList.remove('open')})
document.addEventListener('click',e=>{if(!e.target.closest('#side,#menu'))el('side').classList.remove('open')})
function signalAccount(){
 try{localStorage.setItem('paycore-session-change',Date.now().toString())}catch{}
}
function clearAccount(){
 document.body.classList.add('signedOut')
 for(const id of ['view','print','modal','nav'])document.getElementById(id).innerHTML=''
 document.getElementById('modal').close()
 location.reload()
}
window.addEventListener('storage',e=>{if(e.key==='paycore-session-change')clearAccount()})
window.addEventListener('pageshow',e=>{if(e.persisted)clearAccount()})
async function api(path,b){
 let user=activeUser?{'X-PC-User':activeUser}:{}
 let res=await fetch(path,b?{method:'POST',headers:{...user,'Content-Type':'application/json','X-PayCore':'pilot'},body:JSON.stringify(b)}:{headers:user})
 if(res.status===204)return
 if(!res.ok){
  if(res.status===401&&path!='/me'&&path!='/login')location.reload()
  let reason=await res.json().catch(()=>({}))
  throw Error(reason.detail||'Request failed ('+res.status+')')
 }
 return res.json()
}
async function logout(){await api('/logout',{});signalAccount();clearAccount()}
async function login(e){e.preventDefault();try{
 await api('/login',{user:document.getElementById('user').value.trim().toLowerCase(),password:document.getElementById('pw').value})
 signalAccount();location.reload()
}catch(err){document.getElementById('help').textContent=err.message}}
/*DESK*/
async function boot(){
 const account=document.getElementById('account')
 let m
 try{m=await api('/me')}catch{
 account.innerHTML='<form onsubmit="login(event)"><label>Username<input id=user required autocomplete=username></label><label>Password<input type=password id=pw required autocomplete=current-password></label><button class=main>Sign in</button></form><div id="demo-box" style="margin-top:16px"></div>';
 try{
  const info=await api('/demo-info');
  if(info&&info.enabled){
   document.getElementById('help').textContent='Public synthetic sandbox — pick any role below or enter credentials. Data resets automatically on restart.';
   const box=document.getElementById('demo-box');
   const btns=info.accounts.map(a=>`<button type="button" style="padding:7px 9px;font-size:12px;text-align:left" onclick="document.getElementById('user').value='${a.user}';document.getElementById('pw').value='${info.password}'"><b>${a.label}</b><br><small>${a.user}</small></button>`).join('');
   box.innerHTML=`<div style="border-top:1px solid #dce4e1;padding-top:14px"><small style="display:block;font-weight:700;color:#086650;margin-bottom:6px">DEMO ACCOUNTS (SYNTHETIC DATA ONLY)</small><small style="display:block;margin-bottom:8px">Shared sandbox password: <code>${info.password}</code></small><div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px">${btns}</div></div>`;
  } else {
   document.getElementById('demo-box').innerHTML='<p>Use the demo-logins.txt file opened by this session. Synthetic records only.</p>';
  }
 }catch{
  document.getElementById('demo-box').innerHTML='<p>Use the demo-logins.txt file opened by this session. Synthetic records only.</p>';
 }
 return}
 activeUser=m.user
 document.title=roleLabel(m.user)+' | PayCore NG'
 document.getElementById('account').innerHTML=''
 document.getElementById('help').textContent='Loading your workspace…'
 setTimeout(clearAccount,2700000)
 if(m.role==='Employee'||['hrlead','checker','signer'].includes(m.user))return limited(m,await api('/desk'))
 const D=await api('/data')
 document.body.classList.remove('signedOut')
 document.querySelector('header .tab').textContent='Apex Group  /  '+roleLabel(m.user)
 document.getElementById('exit').textContent=m.role+' · Sign out'
 start(D)
}
function start(D){
/*CODE*/
Object.assign(window,{saveBudget,eventLog,openIssues,draw,download,renderDirectory,profile,printRows,schedule,historyView,exportLoans,calculate,structure,resolve,acknowledge,change,uploadBank,preview,csv,journal,summaryRows,approvedOnly,getState,codes,$,D})
Object.defineProperties(window,{company:{get:()=>company,set:v=>company=v},period:{get:()=>period,set:v=>period=v}})
const prev=JSON.parse(sessionStorage.getItem('view-'+D.user)||'null')
if(prev&&months.includes(prev[1])){period=prev[1];company=codes.includes(prev[2])?prev[2]:'';page=prev[0]}
draw()
let msg=sessionStorage.getItem('notice');if(msg){toast(msg);sessionStorage.removeItem('notice')}
}
boot().catch(e=>{document.body.classList.add('signedOut');document.getElementById('help').textContent=e.message;document.getElementById('account').innerHTML='<button onclick="location.reload()">Retry</button> <button onclick="logout()">Sign out</button>'})
