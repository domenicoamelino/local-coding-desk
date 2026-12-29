// Server-controlled preferences. Render user and model content as text only.
const pages=['General','Servers & connections','Models & providers','Agents','Tools & runtimes','Permissions','Storage & workspaces','Devices & sync','Usage & resources']
let draft,initial,health,storage,tab='General'
const bytes=n=>n<1024?n+' B':n<1048576?(n/1024).toFixed(1)+' KiB':n<1073741824?(n/1048576).toFixed(1)+' MiB':(n/1073741824).toFixed(1)+' GiB'
const date=t=>new Date(t*1000).toLocaleString()
function field(parent,title,key,values){
 const label=el('label',title,parent)
 const input=values?choice(label,values):el('input',null,label)
 if(typeof draft[key]==='number')input.type='number'
 input.value=draft[key]
 input.oninput=()=>{draft[key]=input.type==='number'?Number(input.value):input.value}
 return input
}
function line(parent,name,val){
 const row=el('div',null,parent,'row metric')
 el('span',name,row)
 el('b',String(val),row)
}
function toggle(parent,key,title){
 const c=check(parent,title)
 c.checked=draft.switches[key]
 c.onchange=()=>draft.switches[key]=c.checked
}
function stats(root,name,val){
 const card=el('div',null,root,'stat')
 el('small',name,card);el('h2',val,card)
}
async function loadPanel(name){
 tab=name
 const view=$('panel')
 view.replaceChildren()
 document.querySelectorAll('#tabs button').forEach(b=>b.classList.toggle('selected',b.textContent===name))
 el('h2',name,view)
 const note=t=>el('p',t,view)
 if(name==='General'){
   field(view,'Server display name','name')
   field(view,'Maximum correction cycles','corrections',[1,2,3]).oninput=e=>draft.corrections=Number(e.target.value)
   note('Preferences apply to new requests. Disabling an operation can also block pending approvals.')
   line(view,'Owner access','Private connection · 8-hour session')
   line(view,'Development jobs','One at a time')
 }else if(name===pages[1]){
   line(view,'Host',health.host)
   line(view,'Protected inference endpoint',initial.endpoint)
   line(view,'Gateway',health.gateway?'Connected':'Unavailable')
   for(const [unit,value] of Object.entries(health.services))line(view,unit,value)
   button(view,'Test connection',async()=>{health=await api('/health');await loadPanel(name)})
   if(!secureDesk)button(view,'Change server on laptop',()=>api('/connection',{}),'secondary')
   note('Confirm the SSH host and paths in the desktop dialog, then reopen the launcher. Each server manages its own inference policy.')
 }else if(name===pages[2]){
   field(view,'OpenAI Expert · ChatGPT subscription','expert',current.models)
   field(view,'Reasoning effort','effort',['low','medium','high'])
   const budget=field(view,'Expert input token budget per request','expertBudget')
   budget.min=1024;budget.max=32768
   note('1,024–32,768 estimated tokens for the full outgoing text. API cost assumes standard rates, 1,100 extra input tokens and 300 output tokens. Subscription usage varies.')
   const options=Object.keys(health.models).filter(k=>health.models[k])
   const input=field(view,'Developer · Ollama','developer',[...new Set([draft.developer,...options])])
   const ctx=note('')
   const context=()=>ctx.textContent='Model context · '+(health.models[draft.developer]||'unavailable')+' tokens'
   input.onchange=context;context()
   field(view,'Output ceiling in tokens','output')
   const inv=el('details',null,view)
   el('summary','Installed model inventory · '+Object.keys(health.models).length,inv)
   for(const [k,v] of Object.entries(health.models))line(inv,k,v?v+' context':'Not approved for this runtime')
   note('Only profiles registered for local tools and screenshots are selectable. Available memory and an idle model slot are checked before execution.')
 }else if(name===pages[3]){
   note('Add Markdown guidance to the built-in rules. Instructions cannot grant permissions. Expert guidance is included in the text preview.')
   for(const role of ['expert','developer']){
     const details=el('details',null,view)
     el('summary',role+' · built-in AGENTS.md',details)
     el('pre',initial.defaults[role],details)
     const label=el('label',role+' · additional Markdown',view)
     const area=el('textarea',null,label)
     area.rows=6;area.maxLength=900;area.value=draft.roles[role]
     area.oninput=()=>draft.roles[role]=area.value
   }
 }else if(name===pages[4]){
   line(view,'Pinned runtime',health.image||'Unavailable')
   const labels=['Node.js','Python','Git','OpenCode','Playwright']
   health.runtime.forEach((v,i)=>line(view,labels[i],v))
   note('These switches authorize use of the installed runtime. Disabling a mandatory check blocks Build. Installation and arbitrary shell access are unavailable here.')
   for(const [k,n] of Object.entries({node:'Node syntax check',python:'Python syntax check',playwright:'Playwright and Chromium',docker:'Isolated Docker execution',git:'Git starter copies'}))toggle(view,k,n)
 }else if(name===pages[5]){
   note('Turn operations off to restrict the desk. Turning them on still requires the existing approvals.')
   for(const [k,n] of Object.entries({cloud:'Text transfers to OpenAI',build:'Local development',images:'Local screenshot analysis',create:'Create files',modify:'Modify files',delete:'Delete listed files with backup',sync:'Return results to laptop',fallback:'Trusted sample browser isolation'}))toggle(view,k,n)
   const policy=el('details',null,view)
   el('summary','Fixed owner protections',policy)
   for(const [k,v] of Object.entries(initial.policies))line(policy,k.replaceAll('_',' '),v)
 }else if(name===pages[6]){
   storage=await api('/storage')
   if(tab!==name)return
   const cards=el('div',null,view,'cards')
   const total=filter=>bytes(storage.entries.filter(filter).reduce((s,w)=>s+w.bytes,0))
   stats(cards,'Available',bytes(storage.free));stats(cards,'Disk size',bytes(storage.total))
   stats(cards,'Folder jobs',total(()=>true));stats(cards,'Synced copies',total(w=>w.status==='synced'))
   const meter=el('progress',null,view);meter.max=storage.total;meter.value=storage.total-storage.free
   field(view,'Remove synced copies after this many days · 0 keeps them','retention')
   note('Only paired folder jobs appear here. Cleanup removes server copies and their run records. Your original laptop folder and backups are preserved.')
   button(view,'Refresh storage',()=>loadPanel(name),'secondary')
   for(const w of storage.entries){
     const a=el('article',null,view)
     line(a,w.label+' · '+w.status,bytes(w.bytes))
     el('p',w.machine+' · '+date(w.created),a)
     const d=el('details',null,a)
     el('summary',w.sid+' · server folders',d);el('pre',w.folders.join('\n'),d)
     if(w.issue)el('p',w.issue,a)
     if(!w.mine)continue
     const manage=async op=>{await api('/manage',{op,sid:w.sid,confirm:w.sid});await loadPanel(name)}
     if(['synced','uploaded','discarded'].includes(w.status))button(a,'Delete server copy',async()=>{
       if(confirm('Permanently remove '+bytes(w.bytes)+' for '+w.label+' · '+w.sid+' and its run history on the server?'))await manage('clean')
     },'secondary')
     if(w.status==='working')button(a,'Discard unfinished request',async()=>{
       if(confirm('Abandon this unfinished request? Active and validated jobs are protected.'))await manage('discard')
     },'secondary')
     if(w.transfer)button(a,'Sync details',()=>syncDetails(w),'secondary')
     else if(['conflict','held'].includes(w.status))button(a,'Retry delivery',()=>manage('retry'))
   }
 }else if(name===pages[7]){
   if(secureDesk)companionPanel(view)
   else line(view,'Companion',current.copies.online?'Connected':'Offline')
   note('Use + New change to refresh an authorized folder. Only the original device receives approved files. Resolve conflicting edits locally before retrying from Storage.')
   for(const w of current.copies.entries)line(view,w.machine+' · '+w.label,w.status)
 }else{
   const counts=current.flows.map(expertUsage)
   const sum=k=>counts.reduce((s,m)=>s+m[k],0)
   const cards=el('div',null,view,'cards')
   stats(cards,'Available RAM',bytes(health.available*1048576))
   stats(cards,'GPU busy',health.gpu==null?'Unknown':health.gpu+'%')
   stats(cards,'1 min load',health.load+' / '+health.cpu+' CPUs')
   stats(cards,'Expert calls',sum('calls'))
   stats(cards,'OpenAI tokens',sum('total').toLocaleString())
   line(view,'Reported input / output',sum('input')+' / '+sum('output'))
   line(view,'Local requests',current.flows.reduce((s,f)=>s+(f.events||[]).filter(x=>x.stage==='inference').length,0))
   note('Usage covers displayed web flows and the most recent local attempt per flow. Counts exclude failed transfers and are not subscription balances.')
   for(const m of health.resident)line(view,m.name,m.context+' context')
   field(view,'Minimum available memory in MiB · floor '+initial.minimum,'reserve')
   button(view,'Refresh resources',async()=>{health=await api('/health');await loadPanel(name)},'secondary')
 }
}
function companionPanel(view){
 const c=current.copies
 el('h3','Windows companion',view)
 const status=el('p','',view)
 status.id='companionStatus'
 paintCompanion()
 if(!c.registered)el('p','Optional for server projects. To sync local files, download the installer and pair it on this PC. Choose Workspace to skip.',view)
 if(c.installer){
  button(view,'Download Windows installer',async()=>{
   const r=await fetch('/DeskSetup.exe',{credentials:'omit',headers:authHeaders()})
   if(!r.ok||!r.headers.get('Content-Type')?.startsWith('application/octet-stream'))throw Error('Installer unavailable')
   const a=document.createElement('a')
   a.href=URL.createObjectURL(await r.blob());a.download='DeskSetup.exe';a.click()
   setTimeout(()=>URL.revokeObjectURL(a.href),60000)
  },'secondary')
  el('p','Windows x64 · unsigned. Existing script users should keep their current connection.',view)
 }
 if(!c.registered){
  const pair=el('div',null,view)
  const code=el('input',null,pair)
  code.readOnly=true;code.hidden=true;code.autocomplete='off'
  code.setAttribute('aria-label','Private pairing text')
  let timer
  button(pair,'Generate pairing code',async()=>{
   const result=await api('/pair-code',{})
   code.value=location.origin+' '+result.code
   code.hidden=false;code.select()
   clearTimeout(timer)
   timer=setTimeout(()=>{code.value='';code.hidden=true},300000)
  })
  el('p','Copy the entire line into DeskSetup on this PC within five minutes. Keep this tab open. Never share this code.',pair)
  pair.id='pairSetup'
 }
 el('p','Use the tray icon to reconnect, quit or disable startup. A new computer needs its own folder authorization.',view)
}
function paintCompanion(){
 const n=$('companionStatus')
 if(!n||!current)return
 const c=current.copies
 n.classList.toggle('approvalNotice',!!c.approval)
 n.textContent=[laptopPrompt(c),c.device,c.online?'Connected':c.registered?'Waiting for laptop':'Not paired',c.version==='script'?'Script companion':c.version,c.seen?'Last check-in '+date(c.seen):'',c.issue].filter(Boolean).join(' · ')
 if(c.registered&&$('pairSetup'))$('pairSetup').remove()
}
async function settings(){
 $('work').hidden=true;$('settings').hidden=false
 $('settings').replaceChildren()
 el('p','Reading server health…',$('settings'))
 ;[initial,health]=await Promise.all([api('/settings'),api('/health')])
 draft=structuredClone(initial.value)
 const root=$('settings');root.replaceChildren()
 const layout=el('div',null,root,'settingsGrid')
 const tabs=el('nav',null,layout);tabs.id='tabs'
 for(const page of pages){
   const link=el('button',page,tabs,'secondary')
   link.onclick=()=>loadPanel(page).catch(e=>{$('error').textContent=e.message})
 }
 const view=el('section',null,layout);view.id='panel'
 const controls=el('section',null,root)
 const save=async restore=>{
   const confirmRetention=restore||draft.retention!==initial.value.retention&&draft.retention
   if(confirmRetention&&!confirm('This may enable automatic removal of synchronized server copies and their job history. Continue?'))return
   await api('/settings',{value:draft,version:initial.version,restore,confirm:true})
   location.reload()
 }
 button(controls,'Save settings',()=>save(null))
 button(controls,'Restore defaults',()=>save('default'),'secondary')
 if(initial.history.length){
   const menu=choice(controls,initial.history.map(v=>date(v.time)+' · '+v.id))
   button(controls,'Restore version',()=>save(initial.history[menu.selectedIndex].id),'secondary')
 }
 el('p','Save reloads the desk. Finish editing any unsent request first.',controls)
 await loadPanel(tab)
}
$('prefs').onclick=()=>run(async()=>{$('workspace').hidden=false;$('prefs').hidden=true;await settings()})
$('workspace').onclick=()=>{$('workspace').hidden=true;$('prefs').hidden=false;$('work').hidden=false;$('settings').hidden=true}
