const $=s=>document.getElementById(s)
let current, busy=false
async function api(url,data){
 const res=await fetch(url,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{})
 const result=await res.json()
 if(res.status===401){$('desk').hidden=true;$('locked').hidden=false;$('logout').hidden=true;return}
 if(!res.ok)throw Error(result.error||'Connection unavailable')
 return result
}
async function run(fn){
 if(busy)return
 busy=true
 $('error').textContent=''
 try{await fn()}catch(err){$('error').textContent=err.message}finally{busy=false}
}
async function refresh(){
 const data=await api('/state')
 if(!data)return
 current=data
 $('desk').hidden=false;$('logout').hidden=false;$('locked').hidden=true
 const a=data.account
 const ok=a.status==='connected',pending=['starting','waiting'].includes(a.status)
 $('status').textContent='ChatGPT · '+a.status
 $('connect').textContent=ok?'Disconnect':pending?'Signing in…':'Sign in with ChatGPT'
 $('connect').disabled=pending
 $('device').hidden=a.status!=='waiting'
 $('code').textContent=a.code||''
 $('link').href=a.url||'#'
 render(data)
}
$('connect').onclick=()=>run(async()=>{
 const logout=current.account.status==='connected'
 if(logout&&!confirm('Disconnect the dedicated OpenCode account from this server?'))return
 await api(logout?'/disconnect':'/connect',{});await refresh()
})
$('logout').onclick=()=>run(async()=>{await api('/logout',{});location.reload()})
let active, prior='', panel, pending=''
function el(tag,text,parent,cls){
 const node=document.createElement(tag)
 if(text!=null)node.textContent=text
 if(cls)node.className=cls
 if(parent)parent.append(node)
 return node
}
function button(root,label,fn,cls){
 const b=el('button',label,root,cls)
 b.onclick=()=>run(async()=>{
   b.disabled=true
   const old=b.textContent
   b.textContent='Working…'
   try{await fn();prior='';await refresh()}finally{b.disabled=false;b.textContent=old}
 })
 return b
}
function choice(root,options){
 const input=el('select',null,root)
 for(const x of options)el('option',x,input)
 return input
}
function check(root,label){
 const l=el('label',null,root)
 const c=el('input',null,l);c.type='checkbox'
 l.append(' '+label);return c
}
function create(data){
 const form=el('section',null,$('work'))
 el('small','NEW REQUEST',form)
 const row=el('div',null,form,'row')
 const project=choice(row,Object.keys(data.projects));project.setAttribute('aria-label','Project')
 const model=choice(row,data.models);model.setAttribute('aria-label','Expert model')
 const hint=el('p',null,form)
 const input=el('textarea',null,form);input.rows=4;input.maxLength=1600
 input.setAttribute('aria-label','Functional request')
 input.placeholder='Describe the change and how you will know it works.'
 const update=()=>{
  const p=data.projects[project.value]
  if(!p){hint.textContent='Register a project on the server to begin.';return}
  hint.textContent='Developer · '+p.developer+'   /   Editable · '+p.files.join(', ')
  input.value=p.goal
 }
 project.onchange=update;update()
 const starters=Object.keys(data.projects).filter(k=>data.projects[k].starter)
 if(starters.length){
   const d=el('details',null,form)
   el('summary','Create a project from a starter',d)
   const source=choice(d,starters);source.setAttribute('aria-label','Starter')
   const label=el('input',null,d);label.placeholder='New project name';label.maxLength=48
   el('p','Creates a private local Git copy of the starter revision. No commit, push or cloud call.',d)
   button(d,'Create private copy',async()=>{
     const revision=data.projects[source.value].revision
     if(!confirm('Copy '+source.value+' at '+revision+' into a new private project named '+label.value+'?'))return
     await api('/create',{project:source.value,label:label.value,revision,confirm:true})
     location.reload()
   },'secondary')
 }
 button(form,'Preview Expert request',async()=>{
   const r=await api('/new',{project:project.value,model:model.value,goal:input.value})
   active=r.id
 })
 el('p','Uses the project’s registered checks. Previewing sends nothing to OpenAI.',form)
 panel=el('div',null,$('work'))
}
function render(data){
 if(!panel)create(data)
 const f=data.flows.find(x=>x.id===active)||data.flows[0]
 if(!f)return
 active=f.id
 const key=JSON.stringify([f,data.account.status,data.flows.length])
 if(key===prior)return
 prior=key
 const prev=Array.from(panel.querySelectorAll('details')).map(x=>x.open)
 panel.replaceChildren()
 const s=el('section',null,panel)
 el('small','RUN HISTORY',s)
 const list=choice(s,data.flows.map(x=>new Date(x.created*1000).toLocaleString()+' · '+x.project+' · '+x.phase+' · '+x.id))
 list.selectedIndex=data.flows.indexOf(f)
 list.setAttribute('aria-label','Run history')
 list.onchange=()=>{active=data.flows[list.selectedIndex].id;render(data)}
 el('h2',f.project,s)
 el('p',f.goal,s)
 const stage=f.phase==='owner_approval'?(f.report?f.report.status:f.approved?'running':'awaiting approval'):f.phase
 const events=f.events||[]
 const row=el('div',null,s,'pipeline')
 const names=['Plan','Build','Verify','Review']
 const index=f.phase==='owner_review'?4:f.phase==='review'?3:f.report||events.some(x=>x.stage==='verify')?2:f.phase==='owner_approval'?1:0
 names.forEach((name,i)=>el('span',(i<index?'✓ ':'')+name,row,i<index?'done':i===index?'active':''))
 for(const m of f.messages){
   const a=el('article',null,s)
   el('small',f.model+' · '+m.result.decision+' · '+m.seconds+'s',a)
   el('p',m.result.message,a)
   el('small',Object.entries(m.usage).map(([k,v])=>v+' '+k.replace('_',' ')).join('  ·  '),a)
 }
 const detail=(name,value)=>{
   const d=el('details',null,s)
   el('summary',name,d)
   el('pre',typeof value==='string'?value:JSON.stringify(value,null,2),d)
   return d
 }
 if(f.job){
   el('h3',f.developer+' · '+stage,s)
   el('p','Attempt '+f.runs.length+' · Job '+f.job+' · revision '+f.revision.slice(0,9),s)
   if(events.length){
     const n=events.filter(x=>x.stage==='inference').length
     const last=events.at(-1)
     el('p',n+' model requests · '+last.stage+' · '+new Date(last.time*1000).toLocaleTimeString(),s)
     detail('Local activity',events.map(x=>new Date(x.time*1000).toLocaleTimeString()+'   '+x.stage+' '+(x.role||'')+(x.seconds?' · '+x.seconds+'s':'')).join('\n'))
   }
   if(f.report)detail('Checks and results',{...f.report,...f.evidence,...f.geometry}).open=true
 }
 const send=(path,more={})=>api(path,{id:f.id,digest:f.preview?.digest||f.digest,...more})
 if(f.preview){
   el('h3',f.phase==='plan'?'Review what goes to OpenAI':'Review the test evidence',s)
   el('pre',f.preview.text,s)
   if(!f.sent){
     const consent=check(s,'Share this text with '+f.model+' using ChatGPT subscription usage')
     button(s,'Send to Expert',async()=>{
        if(!consent.checked||data.account.status!=='connected')throw Error('Connect and confirm this text transfer first.')
        await send('/share',{consent:true})
     })
   }else if(f.reply)button(s,'Import saved decision',()=>send('/import'))
   else el('p','Already submitted. If no decision arrives, check the account and start a fresh reviewed request.',s)
 }else if(f.phase==='owner_approval'){
   if(!f.approved){
     el('h3','Approve local development',s)
     el('pre',JSON.stringify(f.plan,null,2),s)
     el('p','Valid until '+new Date(f.expires*1000).toLocaleTimeString(),s)
     const images=check(s,'Allow screenshots to this local Qwen model only')
     const alt=f.trusted&&check(s,'Trusted sample only · use offline container isolation without Chromium’s internal sandbox')
     button(s,'Approve Build',()=>send('/build',{images:images.checked,container:!!alt.checked}))
   }else if(!f.report){
     button(s,'Stop job',async()=>{if(confirm('Stop this local Build?'))await send('/stop')},'secondary')
   }else{
     if(f.report.status!=='owner_review')button(s,'Prepare fresh local retry',()=>send('/retry'),'secondary')
     const probe=check(s,'Measure layout and colors for a single-click text change')
     button(s,'Prepare review locally',()=>send('/collect',{geometry:probe.checked}))
   }
 }else el('h3',f.phase==='owner_review'?'Ready for owner review · no changes published':f.phase,s)
 panel.querySelectorAll('details').forEach((d,i)=>{if(prev[i]!=null)d.open=prev[i]})
}
const ticket=location.hash.slice(1)
history.replaceState(null,'','/')
run(async()=>{if(ticket)await api('/unlock',{ticket});await refresh()})
setInterval(()=>{if(!busy&&current)refresh().catch(()=>{$('error').textContent='Connection lost. Check your SSH tunnel.'})},2500)
