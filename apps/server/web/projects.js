// Project navigation is independent of request and attempt approval.
let focusProject='', focusRun='', editorKey='', awaiting=null
const folds=new Map(), notes=new Map()
function titleFor(f){
 const raw=(f.request||f.goal||'Change').split('\n')[0].replace(/^(please |i would like to |can you )/i,'')
 return raw.length>58?raw.slice(0,55).replace(/\s+\S*$/,'')+'…':raw
}
function branch(host,id,title,open){
 const node=el('details',null,host)
 node.open=folds.get(id)??open
 el('summary',title,node)
 node.ontoggle=()=>{if(node.isConnected)folds.set(id,node.open)}
 return node
}
function selectRun(f,pid){
 active=f?.id;focusProject=pid;focusRun=f?.id||''
 folds.set(pid,true)
 if(f)folds.set('change'+(f.thread||f.id),true)
 prior=treeKey=editorKey=''
 $('workspace').click();render(current);panel.scrollTop=0
 if(innerWidth<900)collapse(true)
}
function projectTree(data){
 const q=$('filter').value.toLowerCase()
 const items=data.flows
 const key=JSON.stringify([active,focusProject,q,data.library,items.map(f=>[f.id,f.phase,f.approved,f.report?.status,f.fileCounts,f.job,f.lifecycle])])
 if(key===treeKey)return
 treeKey=key
 const nav=$('tree'),top=nav.scrollTop
 nav.replaceChildren()
 const archived=branch(nav,'archived','Archived',false)
 for(const [id,p] of Object.entries(data.library)){
   const runs=items.filter(f=>f.pid===id)
   const hot=runs.some(isBusyChange)
   if(q&&!hot&&![p.name,...runs.flatMap(f=>[f.id,f.goal])].join(' ').toLowerCase().includes(q))continue
   const group=branch(p.archived?archived:nav,id,p.name,id===focusProject||!!q)
   if(hot){group.open=true;if(p.archived)archived.open=true}
   group.classList.toggle('selected',id===focusProject)
   const actions=el('div',null,group,'projectActions')
   if(!data.viewOnly&&!p.archived&&!p.readonly){
     const add=el('button','+ New change',actions)
     add.onclick=()=>{
       if(notes.get(id+':new')&&!confirm('Discard the unsent draft and start a blank change?'))return
       notes.delete(id+':new');focusProject=id;active='draft:'+id;focusRun=''
       prior=treeKey=editorKey='';$('workspace').click();render(current)
       if(innerWidth<900)collapse(true)
       $('changeText').focus()
     }
   }
   const menu=el('button','•••',actions)
   menu.hidden=data.viewOnly||!!p.readonly
   menu.title='Project settings · '+p.name;menu.setAttribute('aria-label',menu.title)
   menu.onclick=()=>run(()=>projectOptions(id))
   const groups=new Map()
   for(const f of runs){
     const t=f.thread||f.id
     if(!groups.has(t))groups.set(t,[])
     groups.get(t).push(f)
   }
   for(const [t,list] of groups){
     const item=branch(group,'change'+t,titleFor(list.at(-1)),list.some(x=>x.id===active))
     item.className='change'
     if(list.some(isBusyChange)){item.open=true;item.classList.add('hotChange')}
     item.querySelector('summary').onclick=()=>{
       if(!item.open&&!list.some(x=>x.id===active))setTimeout(()=>selectRun(list[0],id),0)
     }
     for(const f of list){
       const b=el('button',null,item,f.id===active?'chosen':'')
       b.title=f.request||f.goal
       if(list.length>1)el('strong',titleFor(f),b)
       const state=f.ownerChoice?'Your decision':f.phase==='owner_approval'?(f.report?.status||(f.approved?'Running':'Awaiting approval')):f.phase
       const lc=f.lifecycle
       el('span',isBusyChange(f)?(lc.state==='stopping'?'Stopping':lc.actor):lc?.state==='frozen'?'Frozen':state.replaceAll('_',' '),b,isBusyChange(f)?'running':'')
       if(isBusyChange(f)){
         b.classList.add('hotRun')
         changeClock(b,lc.start)
         if(!data.viewOnly)lifeButton(item,f,'stop','Stop')
       }
       el('time',new Date(f.created*1000).toLocaleString(),b)
       b.onclick=()=>selectRun(f,id)
       for(const [n,c] of Object.entries(f.fileCounts||{})){
         const file=el('div',null,item,'file');el('span',n,file)
         if(c){el('b','+'+c[0],file);el('i','−'+c[1],file)}
       }
     }
   }
 }
 if(archived.children.length===1)archived.remove()
 else nav.append(archived)
 nav.scrollTop=top
}
async function projectOptions(pid){
 const p=current.library[pid]
 const dlg=el('dialog',null,document.body,'projectDialog')
 dlg.onclose=()=>dlg.remove()
 const bar=el('div',null,dlg,'row')
 el('h2',p.name,bar);el('button','Close',bar).onclick=()=>dlg.close()
 const status=el('p',p.sid?p.status+' · '+p.sid:'Registered repository',dlg)
 const fields=el('div',null,dlg,'row')
 const expert=choice(el('label','Expert',fields),current.models)
 expert.value=p.model||current.preferred||current.models[0]
 const dev=choice(el('label','Developer',fields),[p.developer||current.developer])
 const memory=el('textarea',null,el('label','Project memory · included in future Expert previews',dlg))
 memory.maxLength=600;memory.rows=3;memory.value=p.memory||''
 const limits=el('details',null,dlg);el('summary','Tools and permissions',limits)
 const boxes={}
 for(const k of ['create','modify','delete','node','python','playwright','docker','images','fallback','build','cloud']){
   const box=check(limits,k);box.checked=!(p.disabled||[]).includes(k);boxes[k]=box
 }
 el('p','Global restrictions and each owner approval still apply.',limits)
 const archive=check(dlg,'Archive this project')
 const err=el('p','',dlg)
 archive.checked=!!p.archived
 const action=(title,fn)=>button(dlg,title,async()=>{try{await fn()}catch(e){err.textContent=e.message}},'secondary')
 action('Save project settings',async()=>{
   await api('/project',{pid,op:'settings',memory:memory.value,archived:archive.checked,model:expert.value,developer:dev.value,disabled:Object.keys(boxes).filter(k=>!boxes[k].checked)})
   dlg.close()
 })
 if(p.sid){
   for(const [title,op] of [['Synchronize now','refresh'],['Change local folder','replace']]){
     action(title,async()=>{
       if(!confirm(title+'? Create a new server snapshot. Prior versions and their original delivery targets stay unchanged.'))return
       await api('/project',{pid,op,sid:p.sid})
       status.textContent='Confirm the snapshot on the paired laptop. Close to see the updated status.'
     })
   }
   action('Remove server workspace…',async()=>{
     dlg.close();tab='Storage & workspaces';$('workspace').hidden=false;$('prefs').hidden=true
     await settings()
   })
 }
 dlg.showModal()
 api('/resources').then(h=>{
   if(dlg.isConnected)for(const name of Object.keys(h?.models||{}))if(h.models[name]&&name!==dev.value)el('option',name,dev)
 }).catch(()=>{if(dlg.isConnected)err.textContent='Model discovery unavailable. Current selection retained.'})
}
function composer(data,f){
 const host=$('composer')||el('div',null,$('work'))
 host.id='composer'
 const p=data.library[focusProject]
 host.hidden=!p||!!p.archived||!!p.readonly
 if(host.hidden){editorKey='';return}
 const pid=focusProject
 const key=pid+'-'+(f?.id||'')
 if(key!==editorKey){
   editorKey=key;host.replaceChildren()
   const notice=el('div',null,host,'approvalNotice')
   notice.id='approvalNotice';notice.setAttribute('role','status')
   const row=el('div',null,host,'row')
   const mode=choice(row,f?['New change','Continue / Fix']:['New change']);mode.id='changeMode'
   mode.setAttribute('aria-label','Request type')
   el('strong',p.name,row)
   el('small','',row).id='syncFlag'
   const developer=choice(row,[p.developer||data.developer]);developer.id='nextDeveloper'
   developer.setAttribute('aria-label','Developer for next change')
   developer.title='Developer for next change · Coder uses measurements and owner visual review'
   api('/resources').then(h=>{
     if(developer.isConnected)for(const [name,ctx] of Object.entries(h?.models||{})){
       if(ctx&&name!==developer.value)el('option',name,developer)
     }
   }).catch(()=>{developer.title='Discovery unavailable · saved profile retained'})
   const edit=el('button','Project settings',row,'secondary')
   edit.onclick=()=>run(()=>projectOptions(pid))
   const line=el('div',null,host,'writeLine')
   const input=el('textarea',null,line);input.rows=2;input.id='changeText';const recount=countBrief(input,host)
   input.placeholder='Describe the change and how to verify it…'
   const draft=()=>pid+':'+(mode.selectedIndex?f.id:'new')
   input.oninput=()=>notes.set(draft(),input.value)
   mode.onchange=()=>{developer.disabled=!!(mode.selectedIndex&&f?.ownerChoice?.can_change);input.value=notes.get(draft())||'';recount();if($('sendChange'))composer(current,current.flows.find(x=>x.id===f?.id))}
   mode.onchange()
   const redesign=check(row,'Allow redesign')
   redesign.parentElement.hidden=!!p.registered
   const send=button(line,'Preview request →',async()=>{
     const now=current.library[pid]
     checkBrief(input)
     const goal=input.value.trim()
     if(now.sid&&current.copies.approval)throw Error(laptopPrompt(current.copies))
     if(!goal)throw Error('Describe the change first.')
     const parent=mode.selectedIndex?f.id:null
     const previous=parent&&current.flows.find(x=>x.id===parent)
     if(previous?.ownerChoice?.can_change){
       const a=previous.ownerChoice
       if(!confirm('Prepare a correction to '+a.job+' using its preserved edits and existing file scope? Any pending proposal for this attempt will be withdrawn. A new Build still needs approval.'))return
       await api('/owner',{id:parent,proof:a.proof,decision:'change',confirm:true,note:goal})
       notes.delete(draft());input.value='';mode.selectedIndex=0;mode.onchange()
       return
     }
     let sid=now.sid
     if(sid&&now.status!=='uploaded'){
       if(!current.copies.online){
         if(now.status!=='synced')throw Error('Laptop unavailable. Check Windows for a pending folder dialog or reconnect the companion. Your draft is saved in this tab.')
         if(!confirm('Laptop offline. Use the last synchronized server snapshot? Local changes will be checked at delivery.'))return
         sid=(await api('/project',{op:'offline',pid,sid,confirm:sid})).sid
       }else{
         if(!['synced','linked'].includes(now.status)&&!confirm('This version has outstanding work. Keep it untouched and start from the current laptop files? To finish the existing version, cancel and use its owner controls.'))return
         await api('/project',{pid,sid,op:'refresh'})
         awaiting=pid
         return
       }
     }
     const result=await api('/new',{pid,sid,redesign:redesign.checked,project:now.registered||'folder:'+sid,goal,parent,disabled:now.disabled||[],model:now.model||current.preferred||current.models[0],developer:developer.value})
     notes.delete(draft());active=result.id;focusRun=result.id;editorKey='';awaiting=null
     folds.set('change'+(parent?(f.thread||parent):result.id),true)
   })
   send.id='sendChange'
   input.onkeydown=e=>{if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();send.click()}}
 }
 const pending=p.sid&&data.copies.approval
 const message=laptopPrompt(data.copies)
 if($('approvalNotice').textContent!==message)$('approvalNotice').textContent=message
 $('sendChange').disabled=!!pending
 if(awaiting===pid&&data.copies.issue)awaiting=null
 $('syncFlag').textContent=awaiting===pid?(p.status==='uploaded'?'Folder ready · Click Preview request':'Confirm upload on laptop'):p.sid?(data.copies.issue||p.status+' · '+(data.copies.online?'Laptop connected':'Offline')):'Server repository'
 const correcting=$('changeMode').selectedIndex&&f?.ownerChoice?.can_change
 $('sendChange').textContent=pending?'Waiting for laptop…':correcting?'Prepare correction →':p.sid&&p.status!=='uploaded'&&data.copies.online?'Refresh folder →':'Preview request →'
}

function isBusyChange(f){return ['running','stopping'].includes(f.lifecycle?.state)}
function changeClock(host,start){
 if(!start)return
 const t=el('small','',host,'changeClock')
 t.dataset.start=start
 tickChanges()
}
function tickChanges(){
 for(const t of document.querySelectorAll('.changeClock')){
   const n=Math.max(0,Math.floor(Date.now()/1000-Number(t.dataset.start)))
   t.textContent=Math.floor(n/60)+':'+String(n%60).padStart(2,'0')
 }
}
setInterval(tickChanges,1000)
function lifeButton(host,f,op,label){
 const b=el('button',label,host,op==='stop'?'stopChange':'secondary')
 b.type='button'
 b.onclick=async()=>{
   let typed
   if(op==='delete'){
     typed=prompt('Delete this change, logs and temporary server files only? This cannot be undone. Your project and Git history stay intact. Type '+f.id+' to confirm.')
     if(typed!==f.id)return
   }else if(!confirm(titleFor(f)+' — '+({
     stop:'Stop this change and keep the work so far? Already sent requests and transfers cannot be recalled.',
     original:'Start a separate plan from the original snapshot? The previous attempt stays in history.',
     latest:'Start a fresh plan from the latest saved files? Edits may be incomplete.',
     resume:'Resume the pending step or prepare a linked plan from saved work? A new Build requires fresh approval.'
   })[op]))return
   b.disabled=true
   try{
     $('error').textContent=''
     const r=await api('/lifecycle',{op,id:f.id,proof:f.lifecycle.proof,confirm:true,typed})
     if(r?.id){active=focusRun=r.id;focusProject=f.pid;folds.set('change'+(f.thread||f.id),true)}
     if(op==='delete'&&active===f.id){active=focusRun=''}
     prior=treeKey=''
     await refresh()
   }catch(err){$('error').textContent=err.message}finally{b.disabled=false}
 }
}
function changeControls(host,f){
 const lc=f.lifecycle
 const row=el('div',null,host,'changeControls')
 if(isBusyChange(f)){
   el('strong',lc.state==='stopping'?'Stopping…':lc.actor,row,'hotRun')
   changeClock(row,lc.start)
 }
 if(lc.state==='frozen')el('strong','Frozen',row)
 const names={stop:'Stop',resume:'Resume',original:'Restart · original',latest:'Restart · latest',delete:'Delete change'}
 for(const op of lc.ops)lifeButton(row,f,op,names[op])
}
