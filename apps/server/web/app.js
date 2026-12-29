function ownerPanel(s,f,copy){
 const a=f.ownerChoice
 if(!a||!copy?.mine)return
 if(copy.transfer){button(s,'Open sync details',()=>syncDetails(copy),'secondary');return}
 if(['manual','merged'].includes(copy.step?.state)){el('p','Files were merged locally. Start a new change from the laptop to keep that version.',s);return}
 const box=el('article',null,s,'owner-choice')
 el('small','YOUR DECISION · '+a.job,box)
 el('h3',a.passed?'Implementation passed local checks':'Implementation has unverified changes',box)
 if(a.draft)el('p','Proposal '+a.draft+' has not run. Choosing an action here withdraws that proposal.',box)
 el('p','Changed in this version · '+a.changed.join(', '),box)
 if(a.measurements)detailMeasurements(box,{measurement:a.measurements})
 const summary=['created','modified','deleted'].map(k=>k+' · '+(a.diff[k].join(', ')||'none')).join('\n')
 el('pre','Laptop changes\n'+summary,box)
 const bar=el('div',null,s,'decisions')
 el('strong','Decision · '+a.job,bar)
 const visual=a.visualPending&&check(bar,'I reviewed the local screenshots under Attempts, timing and browser previews.')
 const ack=!a.passed&&check(bar,'I accept the risk of failed or incomplete checks. Keep this result marked unverified.')
 const act=(decision,extra={})=>api('/owner',{id:f.id,proof:a.proof,decision,confirm:true,...extra})
 button(bar,'Accept changes and sync',async()=>{
   if(visual&&!visual.checked)throw Error('Review the local screenshots first.')
   if(!a.passed&&!ack.checked)throw Error('Acknowledge the failed checks first.')
   if(confirm('Accept '+a.job+' and sync to '+copy.machine+' / '+(copy.folder||copy.label)+'?\n'+summary+'\nNo new Build or Git operation.'))await act('accept',{sync:true,visualReviewed:!!visual?.checked,unverified:!!ack.checked})
 })
 if(a.can_review)button(bar,'Request Expert review',async()=>{
   if(confirm('Prepare a local review preview and withdraw any pending proposal?'))await (f.phase==='owner_approval'&&!a.draft?api('/collect',{id:f.id,digest:f.digest,geometry:!!document.getElementById('geometry')?.checked}):act('review'))
 },'secondary')
 if(a.can_change)button(bar,'Request changes',async()=>{
   const note=prompt('Describe the correction within the approved file scope. A new proposal will require your approval.')
   if(note?.trim())await act('change',{note})
 },'secondary')
 button(bar,'Reject changes',async()=>{
   if(confirm('Close this request without delivery? Server history is retained. Previous laptop transfers are not undone.'))await act('reject')
 },'secondary')
}
const $=s=>document.getElementById(s)
const modal=$('newDialog')
const rail=$('rail')
function openHistory(){
 $('workspace').click()
 const history=document.querySelector('.history')
 if(!history){$('filter').focus();return}
 if(innerWidth<900)collapse(true)
 history.open=true
 history.scrollIntoView({block:'nearest'})
 history.querySelector('input').focus()
}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&!modal.open&&innerWidth<900){collapse(true);return}
 if(e.defaultPrevented||e.repeat||e.ctrlKey||e.altKey||e.metaKey||modal.open||$('desk').hidden||e.target.closest('input,textarea,select,[contenteditable]'))return
 const id={n:'newProject',h:'historyKey','/':'filter'}[e.key.toLowerCase()]
 if(!id)return
 e.preventDefault()
 if(id==='filter'){collapse(false);$('filter').focus()}
 else if(id==='historyKey')openHistory()
 else $(id).click()
})
function collapse(value){
 $('desk').classList.toggle('collapsed',value)
 $('toggleRail').setAttribute('aria-expanded',String(!value))
 rail.inert=value
}
const compactRail=matchMedia('(max-width:899px)')
collapse(compactRail.matches)
compactRail.addEventListener('change',e=>collapse(e.matches))
$('toggleRail').onclick=()=>collapse(!$('desk').classList.contains('collapsed'))
$('newProject').onclick=()=>{if(current&&!current.viewOnly)modal.showModal()}
$('closeDialog').onclick=()=>modal.close()
$('filter').oninput=()=>tree(current)
let treeKey=''
function tree(data){
 if(data.library)return projectTree(data)
 const q=$('filter').value.toLowerCase()
 const items=data.flows.filter(f=>[f.project,f.goal,f.id].join(' ').toLowerCase().includes(q))
 const key=JSON.stringify([active,q,items.map(f=>[f.id,f.phase,f.approved,f.report?.status,f.fileCounts,f.job])])
 if(key===treeKey)return
 treeKey=key
 const nav=$('tree')
 nav.replaceChildren()
 const groups=new Map()
 for(const f of items){
   if(!groups.has(f.project))groups.set(f.project,[])
   groups.get(f.project).push(f)
 }
 if(!items.length)el('p',q?'No matching runs':'No requests yet',nav)
 for(const [name,runs] of groups){
   const group=el('details',null,nav)
   group.open=runs.some(r=>r.id===active)||!!q
   group.classList.toggle('selected',runs.some(x=>x.id===active))
   el('summary',name,group)
   for(const f of runs){
     const b=el('button',null,group,f.id===active?'chosen':'')
     b.title=f.goal||name
     b.setAttribute('aria-label',(f.goal||name)+' · '+f.id)
     const state=f.approved&&!f.report&&f.phase==='owner_approval'?'Running':f.ownerChoice?'Your decision':f.phase.replaceAll('_',' ')
     el('span',state,b,state==='Running'?'running':'')
     if(runs.length>1)el('time',new Date(f.created*1000).toLocaleString(undefined,{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}),b)
     b.onclick=()=>{active=f.id;prior='';$('workspace').click();render(current);if(innerWidth<900)collapse(true);panel.scrollTop=0}
     if(f.id===active)for(const [n,counts] of Object.entries(f.fileCounts&&Object.keys(f.fileCounts).length?f.fileCounts:Object.fromEntries([...(f.plan?.edit||[]),...(f.plan?.create||[]),...(f.plan?.remove||[])].map(n=>[n,null])))){
       const file=el('div',null,group,'file')
       el('span',n,file)
       if(counts){el('b','+'+counts[0],file);el('i','−'+counts[1],file)}
     }
   }
 }
}
function modelBar(data,f){
 const host=$('models')
 if(data.viewOnly){host.textContent='View only · '+[f?.model,f?.developer].filter(Boolean).join(' / ');return}
 const key=[f?.id,data.preferred,data.developer].join('/')
 if(host.dataset.key===key)return
 host.dataset.key=key
 host.replaceChildren()
 for(const [role,id,val] of [['Expert','expertPick',f?.model||data.preferred],['Developer','devPick',f?.developer||data.developer]]){
   const b=el('button',null,host)
   el('small',(role==='Developer'?'Dev':role)+':',b);el('strong',val||'Select model',b);const indicator=el('span',null,b,'modelSwitch');indicator.setAttribute('aria-hidden','true')
   b.title='Choose a model for a new request'
   b.onclick=()=>{
     if(id==='devPick'&&$('nextDeveloper')?.offsetWidth){$('nextDeveloper').focus();return}
     modal.showModal();$(id).focus()
   }
 }

}
function resources(r,count=0,prompt='—',rate=null){
 const h=$('system')
 h.replaceChildren()
 h.title='SMARTINI’s services '+(r.smartini?'active':'unconfirmed')+' · '+(rate?rate+' tok/s including prompt':'Speed unavailable')
 $('prefs').classList.toggle('warn',r.smartini===false)
 for(const [name,val] of [['GPU',r.gpu==null?'—':r.gpu+'%'],['Available',r.ram==null?'—':(r.ram/1024).toFixed(1)+' GiB'],['Load',r.load??'—'],['Resident',r.resident?.join(', ')||'None'],['Calls',count],['Prompt',prompt+' / '+(r.context||'—')],['Speed',rate?rate+' t/s':'—']]){
  const cell=el('div',null,h)
  if(name==='GPU'&&Number.isFinite(r.gpu)){
    const ticks=el('span',null,cell,'ticks')
    ticks.setAttribute('aria-hidden','true')
    for(let i=0;i<10;i++)el('i',null,ticks,i<Math.round(r.gpu/10)?'on':'')
  }
  el('small',name,cell);el('strong',String(val),cell).title=String(val)
 }
}

let current, busy=false
const secureDesk=location.protocol==='https:'
function authHeaders(){
 const token=secureDesk&&sessionStorage.getItem('deskSession')
 return token?{'X-Desk-Session':token}:{}
}
if(secureDesk){
 $('accessHint').textContent='Use your authorized Tailscale identity to open this private Desk. '
 $('tailLogin').disabled=true
 $('tailLogin').hidden=false
 $('tailLogin').onclick=()=>run(async()=>{
   const r=await api('/tail-login',{})
   sessionStorage.setItem('deskSession',r.session)
   location.reload()
 })
}
const framesSeen=new Map()
const thumbnails=new IntersectionObserver(items=>{
 for(const item of items)if(item.isIntersecting){
   thumbnails.unobserve(item.target)
   loadFrame(item.target,item.target.dataset.frame)
 }
})
async function loadFrame(img,url){
 const a=img.parentNode
 img.dataset.frame=url
 a.removeAttribute('href')
 img.removeAttribute('src')
 try{
   const res=await fetch(url,{headers:authHeaders(),credentials:'omit'})
   if(!res.ok||!res.headers.get('Content-Type')?.startsWith('image/png'))throw Error()
   const file=await res.blob()
   if(!img.isConnected||img.dataset.frame!==url)return
   if(framesSeen.has(img))URL.revokeObjectURL(framesSeen.get(img))
   const src=URL.createObjectURL(file)
   framesSeen.set(img,src)
   a.href=img.src=src
 }catch{img.alt='Frame unavailable'}
}
function frame(img,path,lazy=false){
 if(!secureDesk){img.src=img.parentNode.href=path;return}
 if(!lazy)return loadFrame(img,path)
 img.dataset.frame=path
 thumbnails.observe(img)
}
async function api(url,data){
 const headers=authHeaders()
 if(data)headers['Content-Type']='application/json'
 const res=await fetch(url,{headers,credentials:secureDesk?'omit':'same-origin',method:data?'POST':'GET',body:data?JSON.stringify(data):undefined})
 const result=await res.json()
 if(res.status===401){if(secureDesk)sessionStorage.removeItem('deskSession');if(modal.open)modal.close();current=null;$('desk').hidden=true;$('locked').hidden=false;$('logout').hidden=true;return}
 if(!res.ok)throw Error(result.error||'Connection unavailable')
 return result
}
async function run(fn){
 if(busy)return
 busy=true
 $('error').textContent=''
 $('modalError').textContent=''
 try{await fn()}catch(err){$('error').textContent=err.message;if(modal.open)$('modalError').textContent=err.message}finally{busy=false}
}
function syncDetails(copy){
 const t=copy.transfer
 if(!t)return
 const dlg=el('dialog',null,document.body,'projectDialog syncDialog')
 dlg.onclose=()=>dlg.remove()
 dlg.dataset.sync=t.proof
 el('h2','Laptop sync · '+t.state,dlg)
 el('p',copy.label+' · '+copy.machine+' · '+(t.checkpoint?'Development copy':'Final delivery')+' · '+t.job,dlg)
 const why=t.issue||(t.state==='terminated'?'Delivery stopped. Local files and the Build are retained.':
   !current.copies.online?'The companion is offline. Reconnect Tailscale and the Windows companion.':
   t.claimed?'The companion has started delivery. Waiting for confirmation.':'Waiting for the paired Windows companion.')
 el('strong',why,dlg)
 if(copy.step?.state==='manual'&&copy.step.job===t.job)el('p','This Build was previously merged manually. If your laptop already contains those edits, terminate this duplicate delivery.',dlg)
 const guidance=/conflict in|overlapping|deleted|merge required/i.test(why)?
   'Your laptop and the Build differ. Back up your work. Try a three-way merge for separate text edits. If changes overlap, compare the affected lines with the uploaded version. Restore only the affected file to its uploaded version before retrying, or keep your changes and start fresh.':
   /replaced|moved|snapshot|checkpoint/i.test(why)?'Check that the original folder still exists. If it moved, stop this transfer and select the correct folder in Project settings.':
   'Check the paired PC, disk space and folder permissions. Close applications locking files. Retry uses the existing approved result and checks local changes again.'
 el('p',guidance,dlg)
 for(const [kind,names] of Object.entries(t.files))if(names.length)el('pre',kind+' · '+names.join('\n'),dlg)
 const actions=el('div',null,dlg,'row')
 function action(label,op,question){
   button(actions,label,async()=>{
     if(!confirm(question))return
     try{await api('/manage',{sid:copy.sid,op,proof:t.proof,confirm:true});dlg.close()}
     catch(err){el('p',err.message,dlg,'over')}
   },'secondary')
 }
 if(t.state==='conflict'&&current.copies.version?.startsWith('6J'))
   action('Resolve conflict · merge','merge-transfer','Merge non-overlapping text changes on the paired PC? Originals are backed up. Overlapping edits stop delivery.')
 if(!t.claimed){
   action('Restart sync','restart-transfer','Retry this approved transfer only?')
   if(t.state!=='terminated')action('Terminate sync','end-transfer','Stop this transfer only? Files already copied stay in place. The Build and its approvals are retained.')
 }
 if(t.state==='terminated'){
   el('p','Use the current laptop files for a separate request. This transfer will stay stopped.',dlg)
   if(copy.flow===active&&$('changeMode'))el('button','Start a new change',dlg).onclick=()=>{
     dlg.close();const mode=$('changeMode');mode.selectedIndex=0;mode.onchange();$('changeText').focus()
   }
 }
 el('button','Close',dlg).onclick=()=>dlg.close()
 dlg.showModal()
}
function syncAlert(data){
 const error=$('error')
 const copies=data.copies?.entries||[]
 const local=copies.filter(c=>c.mine&&c.transfer)
 const c=local.find(c=>c.flow===active)
 const previous=error.querySelector('[data-sync]')
 if(previous&&previous.dataset.sync===c?.transfer?.proof&&c.transfer.state==='conflict'&&!document.querySelector('dialog.syncDialog'))return
 if(previous||/^(Finish the pending transfer first|Resolve the pending transfer first|Wait for synchronization|Connection lost\. Check the Desk)/.test(error.textContent))error.replaceChildren()
 for(const dlg of document.querySelectorAll('dialog.syncDialog'))if(!local.some(x=>x.transfer.proof===dlg.dataset.sync))dlg.close()
 if(!c||data.viewOnly||c.transfer.state==='terminated'||error.textContent)return
 const t=c.transfer
 if(t.state==='pending'&&data.copies.online&&!t.claimed&&!previous)return
 const b=el('button',c.label+' · '+(t.issue||(data.copies.online?'Transfer in progress':'Laptop offline'))+' · Sync details',error,'secondary')
 b.dataset.sync=t.proof
 b.onclick=()=>syncDetails(c)
}
async function refresh(){
 const data=await api('/state')
 if(!data)return
 current=data
 syncAlert(data)
 document.querySelector('.pill').textContent=data.copies?.approval?'Laptop approval pending':'Private / Connected'
 document.querySelector('.pill').title=data.name||'Private server'
 $('desk').hidden=false;$('logout').hidden=false;$('locked').hidden=true
 if(data.viewOnly){
   document.body.classList.add('viewer')
   $('account').hidden=$('prefs').hidden=$('newProject').hidden=true
   document.querySelector('.pill').textContent='Private / View only'
   render(data);return
 }
 const a=data.account
 const ok=a.status==='connected',pending=['starting','waiting'].includes(a.status)
 $('account').querySelector('summary').textContent='ChatGPT · '+a.status+'   /   Account'
 if(!ok)$('account').open=true
 $('status').textContent='ChatGPT · '+a.status
 $('connect').textContent=ok?'Disconnect':pending?'Signing in…':'Sign in with ChatGPT'
 $('connect').disabled=pending
 $('device').hidden=a.status!=='waiting'
 $('code').textContent=a.code||''
 $('link').href=a.url||'#'
 render(data)
 if(secureDesk&&typeof paintCompanion==='function'){
   paintCompanion()
   if(data.copies.registered===false&&!sessionStorage.getItem('setupOffered')){
     sessionStorage.setItem('setupOffered','1')
     tab='Devices & sync'
     $('workspace').hidden=false;$('prefs').hidden=true
     await settings()
   }
 }
}
$('connect').onclick=()=>run(async()=>{
 const logout=current.account.status==='connected'
 if(logout&&!confirm('Disconnect the dedicated OpenCode account from this server?'))return
 await api(logout?'/disconnect':'/connect',{});await refresh()
})
$('logout').onclick=()=>run(async()=>{await api('/logout',{});if(secureDesk)sessionStorage.removeItem('deskSession');location.reload()})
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
function laptopPrompt(c){
 if(!c?.approval)return ''
 const text=c.approval==='refresh'?'Refresh project snapshot':'Select or create your project folder'
 return 'Waiting for laptop approval · Press Alt+Tab on Windows and open “'+text+'”. Confirm or cancel there.'
}
let updateFolders=()=>{}
function countBrief(input,host){
 const meter=el('small','',host,'briefCount')
 const update=()=>{
   const n=Array.from(input.value).length
   meter.textContent=n.toLocaleString('en-US')+' / 10,000 characters · ≈ '+Math.ceil(new TextEncoder().encode(input.value).length/3).toLocaleString('en-US')+' prompt tokens'
   meter.classList.toggle('over',n>10000)
   input.setCustomValidity(n>10000?'Shorten to 10,000 characters. Your text is intact.':'')
 }
 input.addEventListener('input',update);update()
 return update
}
function checkBrief(input){
 if(Array.from(input.value).length>10000)throw Error('Shorten to 10,000 characters. Your draft is intact.')
 if(!input.value.trim())throw Error('Describe the change first.')
}
function showEstimate(host,estimate){
 if(!estimate)return
 const {tokens,budget,over,usd}=estimate
 const label=el('p','≈ '+tokens.toLocaleString()+' / '+budget.toLocaleString()+' Expert input tokens · '+(usd==null?'Price unavailable':'≈ $'+usd.toFixed(4)+' API equivalent'),host,'estimate')
 label.title='Standard uncached pricing. Cost assumes 1,100 extra input and 300 output tokens. Actual subscription usage varies.'
 if(over){label.classList.add('over');label.append(' · Over budget. Edit the brief or change Settings → Models & providers.')}
}
function editBrief(f){
 const dlg=el('dialog',null,document.body,'projectDialog')
 dlg.onclose=()=>dlg.remove()
 el('h2','Edit unsent brief',dlg)
 el('p','Same folder and request. Check the full text again before sending.',dlg)
 const box=el('textarea',null,dlg);box.rows=12;box.value=f.request
 box.setAttribute('aria-label','Revised brief')
 countBrief(box,dlg)
 const error=el('p','',dlg,'over')
 const save=el('button','Update preview',dlg)
 save.onclick=async()=>{
   save.disabled=true
   try{
     checkBrief(box)
     await api('/edit-brief',{id:f.id,goal:box.value,digest:f.preview.digest})
     prior='';await refresh();dlg.close()
   }catch(e){error.textContent=e.message}finally{save.disabled=false}
 }
 el('button','Cancel',dlg,'secondary').onclick=()=>dlg.close()
 dlg.showModal()
}
function create(data){
 if(data.viewOnly){panel=el('div',null,$('work'),'viewport');return}
 const form=el('section',null,modal)
 el('small','NEW REQUEST',form)
 const row=el('div',null,form,'row')
 const pick=button(row,'Choose laptop folder',async()=>{await api('/pick',{});hint.textContent='Select a folder on your computer, then confirm the upload.'})
 const project=choice(row,[]);project.setAttribute('aria-label','Project')
 const model=choice(row,data.models);model.setAttribute('aria-label','Expert model');if(data.preferred)model.value=data.preferred
 model.id='expertPick'
 const dev=choice(row,[data.developer||'Server default'])
 dev.id='devPick';dev.setAttribute('aria-label','Developer model')
 for(const [select,name] of [[project,'Project'],[model,'Expert model'],[dev,'Developer model']]){
   const label=el('label',name,row)
   label.append(select)
 }
 const limits=el('details',null,form)
 el('summary','Tools and permissions',limits)
 el('p','Restrict this request below. Server settings and separate owner approvals still apply.',limits)
 const switches={}
 for(const [id,title] of Object.entries({create:'Create files',modify:'Modify files',delete:'Delete approved files',fallback:'Allow trusted sample fallback'})){
   switches[id]=check(limits,title);switches[id].checked=true
 }
 api('/resources').then(h=>{
   if(!data.flows.length)resources(h)
   for(const [name,context] of Object.entries(h?.models||{}))if(context&&name!==data.developer)el('option',name,dev)
 }).catch(()=>{})
 api('/settings').then(v=>{
   for(const [id,c] of Object.entries(switches))if(v?.value?.switches?.[id]===false){c.checked=false;c.disabled=true}
 }).catch(()=>{})
 const hint=el('p',null,form)
 const device=el('p',null,form)
 const redesign=check(form,'Allow an intentional change to the original page design')
 let copyKey=''
 updateFolders=(d)=>{
   const copies=d.copies
   device.textContent=(copies.online?copies.device+' connected':'Open the desktop launcher for laptop folders')+' · '+(copies.issue||'Choose a new folder here or use + New change under an existing project.')
   if(copies.approval)device.textContent=laptopPrompt(copies)
   device.classList.toggle('approvalNotice',!!copies.approval)
   pick.disabled=!copies.online||!!copies.approval
   const pending=copies.entries.filter(x=>x.mine&&x.status==='uploaded')
   const next=JSON.stringify(pending)
   if(next===copyKey)return
   const previous=JSON.parse(copyKey||'[]')
   const added=copyKey&&pending.find(c=>!previous.some(x=>x.sid===c.sid))
   copyKey=next
   const old=project.value
   project.replaceChildren()
   el('option','Select a project…',project).value=''
   for(const c of pending){
     const option=el('option',c.label+' · '+c.count+' files · '+c.sid.slice(-5),project)
     option.value='folder:'+c.sid
   }
   for(const n of Object.keys(data.projects))el('option',n,project)
   if(added)project.value='folder:'+added.sid
   else if(Array.from(project.options).some(o=>o.value===old))project.value=old
   update()
 }
 const input=el('textarea',null,form);input.rows=4;const updateCount=countBrief(input,form)
 input.setAttribute('aria-label','Functional request')
 input.placeholder='Describe the change and how you will know it works.'
 const update=()=>{
  queueMicrotask(updateCount)
  const local=project.value.startsWith('folder:')
  redesign.parentElement.hidden=!local
  redesign.checked=false
  if(local){hint.textContent=(data.developer||'Local model')+' / Describe one feature. The Expert will propose files and browser checks.';input.value='';return}
  const p=data.projects[project.value]
  if(!p){input.value='';hint.textContent='Choose a laptop folder or explicitly select a registered project.';return}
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
   if(!project.value)throw Error('Choose a laptop folder or select a registered project first.')
   checkBrief(input)
   const r=await api('/new',{project:project.value,sid:project.value.startsWith('folder:')?project.value.slice(7):null,redesign:redesign.checked,model:model.value,developer:data.developer?dev.value:null,disabled:Object.keys(switches).filter(k=>!switches[k].checked),goal:input.value})
   active=r.id;modal.close();$('workspace').click()
 })
 el('p','Check the selected project before submitting. Previewing sends nothing to OpenAI.',form)
 panel=el('div',null,$('work'),'viewport');panel.tabIndex=0
}
function render(data){
 if(!panel)create(data)
 updateFolders(data)
 const drafting=active==='draft:'+focusProject&&data.library?.[focusProject]
 const f=drafting?null:data.flows.find(x=>x.id===active)||(data.library&&focusProject&&focusRun===''?data.flows.find(x=>x.pid===focusProject):data.flows[0])
 if(data.library){
   if(f&&focusRun!==f.id){focusRun=f.id;focusProject=f.pid}
   if(!data.viewOnly)composer(data,f)
 }
 if(drafting){
   tree(data);modelBar(data,null)
   if(prior!==active){
     prior=active;panel.replaceChildren();panel.scrollTop=0
     const blank=el('section',null,panel,'blankChange')
     el('h2','New change · '+drafting.name,blank)
     el('p','Separate request · No previous task selected. Existing changes stay in history.',blank)
     el('p','Describe your change below. If prompted, refresh the folder and confirm the upload on your laptop. Then choose Preview request.',blank)
   }
   return
 }
 if(active!==f?.id)panel.scrollTop=0
 active=f?.id
 tree(data);modelBar(data,f)
 if(!f){if(prior)panel.replaceChildren();if(!panel.children.length){const empty=el('section',null,panel);el('h2',data.library?.[focusProject]?.name||'Start a project',empty);if(!data.viewOnly)button(empty,'Choose a folder or starter',()=>modal.showModal())}prior='';return}
 active=f.id
 const copy=data.copies.entries.find(x=>x.sid===f.sid)
 const key=JSON.stringify([f,f.expires*1000<Date.now(),copy,data.account.status,data.flows.length])
 if(key===prior)return
 prior=key
 const lastScroll=panel.querySelector('.terminal')
 const keep=lastScroll&&lastScroll.scrollTop+lastScroll.clientHeight<lastScroll.scrollHeight-32?lastScroll.scrollTop:null
 const draft=panel.querySelector('textarea[data-question]')
 const prev=panel.dataset.run===f.id?Array.from(panel.querySelectorAll('details')).map(x=>x.open):[]
 panel.dataset.run=f.id
 thumbnails.disconnect()
 for(const url of framesSeen.values())URL.revokeObjectURL(url)
 framesSeen.clear()
 panel.replaceChildren()
 const s=el('section',null,panel)
 const history=el('details',null,s,'history');el('summary','Run history',history).setAttribute('aria-keyshortcuts','H')
 const search=el('input',null,history)
 search.placeholder='Filter by project, request, status or ID'
 search.setAttribute('aria-label','Filter history')
 const list=choice(history,data.flows.map(x=>new Date(x.created*1000).toLocaleString()+' · '+x.project+' · '+x.phase+' · '+x.id))
 list.selectedIndex=data.flows.indexOf(f)
 list.setAttribute('aria-label','Run history')
 search.oninput=()=>{for(const [i,opt] of Array.from(list.options).entries()){
   opt.hidden=!(opt.textContent+' '+data.flows[i].goal+' '+(data.flows[i].report?.status||'')).toLowerCase().includes(search.value.trim().toLowerCase())
 }}
 list.onchange=()=>{active=data.flows[list.selectedIndex].id;render(data)}
 el('h2',f.project,s)
 if(f.lifecycle&&!data.viewOnly)changeControls(s,f)
 const goal=el('details',null,s,'goal');el('summary',f.goal?.slice(0,115)||'Request',goal);el('p',f.goal,goal)
 const stage=f.ownerChoice?'Your decision':f.phase==='owner_approval'?(f.report?f.report.status:f.approved?'running':'awaiting approval'):f.phase
 trafficPanel(s,f,copy,['frozen','stopping'].includes(f.lifecycle?.state)?f.lifecycle.state:stage)
 if(data.viewOnly||['frozen','stopping'].includes(f.lifecycle?.state))return
 const attempt=f.attempts?.find(x=>x.id===f.ownerChoice?.job)||f.attempts?.at(-1)
 if(attempt?.pictures?.length)previewAttempt(s,f,attempt)
 if(copy){
   const box=el('details',null,s);box.open=!!copy.issue||!!copy.step?.issue
   const step=copy.step
   const pending=!!copy.transfer||['pending','conflict'].includes(step?.state)
   const syncState=copy.status==='working'&&f.job&&step?.job===f.job?step.state:copy.status
   el('summary','Laptop sync · '+syncState,box)
   if(f.ownerResult){
     const result=el('p',f.ownerResult.decision==='reject'?'Rejected · no new delivery':'Accepted '+f.ownerResult.job+' · Laptop sync '+syncState,s,'receipt')
     if(f.ownerResult.decision==='accept'&&!f.ownerResult.passed)result.append(' · Unverified')
   }
   el('p',copy.machine+' / '+(copy.folder||copy.label)+(f.job?' ↔ LCD_HOME/runs/'+f.job+'/project':''),box)
   if(copy.mine&&!copy.folder)button(box,'Show laptop path',async()=>{
     if(confirm('Share this local folder path with your private Desk for one minute?'))await api('/manage',{op:'show-folder',sid:f.sid})
   },'secondary')
   if(copy.last_sync)el('p','Last sync · '+new Date(copy.last_sync.finished*1000).toLocaleString()+' · '+copy.last_sync.job,box)
   if(copy.issue||step?.issue)el('p',step?.issue||copy.issue,box)
   if(copy.transfer)button(box,'Sync details and recovery',()=>syncDetails(copy),'secondary')
   if(copy.resolution)el('p',copy.resolution,box)
   const delta=pending?step:f.checkpoint||step
   if(delta){
     for(const k of ['modified','created','deleted'])el('p',delta[k].length+' '+k+' · '+(delta[k].join(', ')||'—'),box)
   }
   if(copy.mine&&f.checkpoint&&!pending)button(box,'Sync a copy without accepting',async()=>{
     if(confirm('Apply the listed changes including deletions to '+copy.label+' with a backup? This may include unverified code.'))await api('/sync-step',{id:f.id,digest:f.digest,snapshot:f.checkpoint.snapshot,consent:true})
   })
   if(step||f.checkpoint)el('small','Sync does not mean tests passed. Check Verify and Review before using the files.',box)
 }
 ownerPanel(s,f,copy)
 const events=f.events||[]
 if(f.evidence?.classification&&!f.ownerChoice&&!f.ownerResult){
   el('h3','Diagnosis · '+f.evidence.classification,s)
   if(f.evidence.measurement)detailMeasurements(s,f.evidence)
 }
 if(f.continuation&&!f.ownerResult){
   el('p','Continue from saved edits in '+f.continuation.id+'. Review the proposed checks and scope before approving.',s)
 }
 if(keep!=null)s.querySelector('.terminal').dataset.keep=keep
 if(f.phase==='question'){
   const box=el('div',null,s,'answerBox')
   el('small','CHATGPT EXPERT · YOUR TURN',box)
   el('h3',f.messages.at(-1).result.message,box)
   const answer=el('textarea',null,box)
   answer.dataset.question=f.question
   answer.rows=4;answer.maxLength=600;answer.placeholder='Type your answer or delegate technical choices to the Developer.'
   answer.setAttribute('aria-label','Answer the Expert')
   if(draft?.dataset.question===f.question)answer.value=draft.value
   el('p','Resume prepares a private preview. You will approve sharing it with ChatGPT separately. No Build starts here.',box)
   button(box,'Answer and resume',async()=>{
    if(!answer.value.trim())throw Error('Enter your answer first.')
    await api('/answer',{id:f.id,question:f.question,answer:answer.value})
   })
 }
 for(const m of f.messages){
   const a=el('article',null,s)
   el('small',f.model+' · '+m.result.decision+' · '+m.seconds+'s',a)
   el('p',m.result.message,a)
   const reply=f.answers?.find(x=>x.question===m.result.message)
   if(reply){el('small','YOUR ANSWER',a);el('p',reply.answer,a)}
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
 if(f.phase==='question'||f.verification?.mode==='Automatic')return
 if(f.repair?.problem)repairPanel(s,f.repair,send)
 else if(f.preview){
   el('h3',f.phase==='plan'?'Review what goes to OpenAI':'Review the test evidence',s)
   el('p',f.model+' / '+f.preview.effort,s)
   showEstimate(s,f.preview.estimate)
   if(!f.sent&&f.phase==='plan'&&f.request?.length===1600)
     el('p','This draft matches the old 1,600-character limit. Check the ending and paste the full request in Edit brief if anything is missing.',s,'approvalNotice')
   if(!f.sent&&f.phase==='plan'&&!f.messages?.length&&!f.runs?.length&&f.request)
     el('button','Edit brief',s,'secondary').onclick=()=>editBrief(f)
   el('pre',f.preview.text,s)
   if(f.preview.estimate?.over&&!f.sent)return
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
     if(!f.verification&&f.sid&&f.runs.length>1&&f.messages.at(-1)?.result.decision==='revise')button(s,'Recheck previous single-file evidence',()=>send('/more-evidence'),'secondary')
     const proposal=el('details',null,s,'buildProposal')
     proposal.open=!f.ownerChoice
     el('summary',(f.continuation?.verify_only?'Recheck the same implementation · ':'Start a separate Build · ')+f.job,proposal)
     const build=proposal
     if(f.plan.redesign)el('p','Redesign enabled for this request. Original style checks are relaxed. If unintended, start again with redesign off.',build)
     el('pre',JSON.stringify(f.plan,null,2),build)
     el('p','Valid until '+new Date(f.expires*1000).toLocaleTimeString(),build)
     if(f.expires*1000<Date.now()){
       button(build,'Refresh expired proposal for review',()=>send('/renew'))
       return
     }
     const textOnly=f.developer==='qwen3coder-opencode:128k'
     const images=check(build,textOnly?'Keep screenshots local for owner review · Coder receives measurements only':'Allow screenshots to the selected local model only')
     const early=f.sid&&check(build,'Sync this Build after development, even if verification fails. Includes approved deletions with backup. Review before running local code.')
     const sync=!textOnly&&f.sid&&check(build,'After successful tests and Expert acceptance, return approved changes to the paired folder with a backup')
     if(!f.trusted)el('p','The Desk checks the Chromium sandbox before starting this Build.',build)
     const alt=f.trusted&&check(build,'Trusted sample only · use offline container isolation without Chromium’s internal sandbox')
     el('p',f.sid?'Laptop folder · '+f.project:'Server project · '+f.project+' · No changes will return to your laptop.',build)
     const auto=f.verification&&!f.roles?.expert&&f.runs.length===1&&!f.plan.remove?.length&&check(build,'Automatic verification and corrections (optional) · send the approved goal, tests and structured results to ChatGPT. Allow up to '+f.verification.limit+' same-scope Qwen corrections, 15,000 estimated Expert tokens. No raw logs, images or code to ChatGPT. No automatic sync. Final decision stays yours.')
     button(build,f.continuation?.verify_only?'Approve checks only':'Approve Build',()=>{
       if(auto?.checked&&(sync?.checked||early?.checked||alt?.checked))throw Error('Disable automatic sync and browser fallback for this mode.')
       if(f.continuation?.verify_only?!confirm('Replay checks on the preserved implementation without development?'):!confirm('Start Developer Build '+f.job+' for '+f.project+'? This runs new development.'+(f.ownerChoice?' This will NOT accept '+f.ownerChoice.job+'.':'')))return
       return send('/build',{automatic:!!auto?.checked,cycleConsent:auto?.checked?'summary-v1':null,intent:'start-build',job:f.job,insteadOf:f.ownerChoice?.proof,images:images.checked,stepSync:early?.checked===true,sync:sync?.checked===true,container:alt?.checked===true})
     })
   }else if(!f.report){
     if(!f.lifecycle)button(s,'Stop job',async()=>{if(confirm('Stop this local Build?'))await send('/stop')},'secondary')
   }else{
     if(!f.ownerChoice&&f.report.status!=='owner_review')button(s,'Retry from original source (excludes partial edits)',()=>send('/retry'),'secondary')
     if(['blocked','interrupted'].includes(f.report.status)){
       el('p','Preserve this attempt and prepare a private failure summary. An offline browser may replay the interaction. No model will run until you approve sharing.',s)
       if(!f.ownerChoice)button(s,'Prepare failure review',()=>send('/collect'))
       return
     }
     const tests=f.plan.assertions||[]
     const probe=tests.filter(x=>x.action==='click').length===1&&tests.every(x=>['click','check'].includes(x.action))&&check(s,'Measure layout and colors for a single-click text change')
     if(probe)probe.id='geometry'
     if(!f.ownerChoice)button(s,'Request Expert review · prepare locally',()=>send('/collect',{geometry:!!probe?.checked}))
   }
 }else el('h3',f.phase==='owner_review'?'Ready for owner review · no changes published':f.phase,s)
 panel.querySelectorAll('details').forEach((d,i)=>{if(prev[i]!=null&&!d.classList.contains('buildProposal'))d.open=prev[i]})
}
const ticket=location.hash.slice(1)
history.replaceState(null,'','/')
run(async()=>{if(ticket&&!secureDesk)await api('/unlock',{ticket});await refresh()}).finally(()=>{if(secureDesk)$('tailLogin').disabled=false})
setInterval(()=>{if(current&&(!busy||document.querySelector('.changeControls')))refresh().catch(()=>{$('error').textContent='Connection lost. Check the Desk and private network.'})},2500)
