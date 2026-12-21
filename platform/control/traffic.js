const $=s=>document.getElementById(s),esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
let data,filter='all',id=location.hash.slice(1),selected=-1,last=''
const label=s=>s==='needs-input'?'Needs input':s==='review'?'Needs review':s==='in-progress'?'In progress':s[0].toUpperCase()+s.slice(1)
const badge=s=>'<span class="tag '+esc(s)+'">'+label(s)+'</span>'
const duration=x=>{if(!x.start)return '—';let n=Math.max(0,Math.floor((x.end||x.paused_at||data.time)-x.start));return Math.floor(n/60)+':'+String(n%60).padStart(2,'0')}
const date=x=>new Date(x.start*1000).toLocaleString(undefined,{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'})
window.addEventListener('hashchange',()=>{id=location.hash.slice(1);filter='all';$('source').value='';$('q').value='';draw()})
const workflowKey=j=>j.workflow_id||j.id
const origin=j=>j.workflow_source||j.source
const overall=j=>({...j,start:j.workflow_start||j.start})
function activity(j){
 return [...(j.history||[]),j].flatMap((a,k)=>
  (a.timeline||[]).map(v=>({...v,attempt:k+1,attempt_id:a.id})))
}
function renderHistory(j){
 const box=$('attempts'),past=j.history||[]
 box.hidden=!past.length
 const signature=JSON.stringify([j.id,past])
 if(box._snapshot===signature)return
 box._snapshot=signature
 box.innerHTML=past.length?'<details><summary>Previous attempts · '+past.length+' &nbsp; / &nbsp; Questions, answers and stage logs</summary>'+
 past.map((a,i)=>'<details><summary>Attempt '+(i+1)+' · '+date(a)+' · '+esc(a.blocked_at||a.source)+' '+badge(a.state)+'</summary>'+
 '<small>'+esc(a.id)+' · '+duration(a)+'</small><p>'+esc(a.title)+'</p>'+
 (a.question?'<strong>Question</strong><pre>'+esc(a.question)+'</pre><strong>Owner answer</strong><pre>'+esc(a.answer||'No saved answer')+'</pre>':'')+
 (a.steps||[]).map(s=>'<details><summary>'+esc(s.name)+' · '+label(s.state)+'</summary><pre>'+esc(s.output||'No output')+'</pre>'+
 (s.calls||[]).map(c=>'<p>'+esc(c.name)+' · '+esc(c.state)+'</p><pre>'+esc(c.output)+'</pre>').join('')+'</details>').join('')+
 '</details>').reverse().join('')+'</details>':''
}

let journalMode='all',journalOpen=false
function decisionRows(j){
 return [...(j.history||[]),j].flatMap((a,k)=>a.steps.flatMap((s,i)=>
  s.decision_view?[{...s.decision_view,attempt:k+1,attempt_id:a.id,step:i+1}]:[]))
}
function card(d){
 if(!d)return ''
 return '<div class="decision"><div class=row><b>'+esc(d.purpose)+'</b><small>'+
 (d.model?esc(d.model)+' &middot; ':'')+(d.recorded?'Recorded':'Reconstructed')+' &middot; '+esc(new Date(d.at*1000).toLocaleString())+'</small></div>'+
 '<p>'+esc(d.reason)+'</p><div class="facts">'+d.evidence.map(v=>'<span>'+esc(v)+'</span>').join('')+
 '</div><div class="destination">Handoff &nbsp; &rarr; &nbsp; '+esc(d.handoff)+'</div></div>'
}
function journal(j,i){
 const box=$('journal'),rows=decisionRows(j)
 box.hidden=!rows.length
 if(!rows.length)return
 if(box.dataset.key!==workflowKey(j)){
  box.dataset.key=workflowKey(j);journalMode='all';journalOpen=false
 }
 const mode=journalMode
 const shown=rows.filter(d=>mode==='all'||(mode==='role'?d.role===j.steps[i]?.name:
   ['failed','review','needs-input','interrupted'].includes(d.state)))
 const latest=j.steps[i]?.decision_view
 const controls=[['all','All attempts'],['role','Selected agent'],['attention','Blockers']]
 const bar='<div class=row><button id="journalToggle" aria-expanded="'+journalOpen+'" aria-controls="journalEntries">'+
 (journalOpen?'&#9662;':'&#9656;')+' Decision log &middot; '+rows.length+'</button>'+
 '<button id="decisionExport">Export decisions</button></div>'
 const list=journalOpen?'<div class="modes">'+controls.map(([v,title])=>
 '<button data-mode="'+v+'" aria-pressed="'+(v===mode)+'">'+title+'</button>').join('')+'</div>'+
 '<div class="entries">'+(shown.reverse().map(d=>'<div class="entry '+esc(d.state)+'"><div class=row><b>Attempt '+d.attempt+' &middot; '+esc(d.role)+'</b>'+badge(d.state)+'</div>'+card(d)+'</div>').join('')||'<p>No matching decisions.</p>')+'</div>':''
 const body=bar+'<div id="journalEntries">'+list+'</div>'+(journalOpen?'':card(latest))
 if(box._body!==body){
  const scroll=box.querySelector('.entries')?.scrollTop||0
  box.innerHTML=body;box._body=body
  if(scroll&&box.querySelector('.entries'))box.querySelector('.entries').scrollTop=scroll
 }
}
function draw(){
 if(!data)return
 const open=data.jobs.filter(x=>x.state==='needs-input')
 $('questions').textContent='Question inbox · '+open.length+' waiting'
 $('questions').style.background=open.length?'#ffd88a':'#58ebc4'
 if(data.audit)$('events').innerHTML=data.audit.map(([a,b,c,d])=>'<div><time>'+esc(new Date(a).toLocaleString())+'</time><span>'+esc(b)+'</span><b>'+esc(c)+'</b><span>'+esc(d)+'</span></div>').join('')
 const h=data.health
 if(h)$('metrics').innerHTML=h.error?'Health check unavailable':[['SMARTINI · '+h.mode,h.blocked.length?'Guard active: '+h.blocked.join(', '):'Checks passed'],['Memory · '+Math.round(h.reserve/1024)+' GiB reserve',(h.free/1024).toFixed(1)+' GiB free'],['Host load · '+h.cpu+' CPUs',h.load.toFixed(2)],['Resident models',h.models.join(' · ')||'None']].map(([k,v])=>'<div><small>'+esc(k)+'</small><b>'+esc(v)+'</b></div>').join('')
 const jobs=data.jobs.filter(j=>(!$('source').value||origin(j)===$('source').value)&&((j.workflow_title||'')+' '+j.title+' '+j.project+' '+(j.attempt_ids||[j.id]).join(' ')+' '+j.steps.map(s=>s.name).join(' ')).toLowerCase().includes($('q').value.toLowerCase()))
 const fits=(j,k)=>k==='all'||j.state===k||k==='failed'&&j.state==='interrupted'
 $('tabs').innerHTML=['all','in-progress','queued','needs-input','paused','done','answered','closed','failed','review'].map(k=>'<button data-k="'+k+'" class="'+(filter===k?'on':'')+'">'+label(k)+' · '+jobs.filter(j=>fits(j,k)).length+'</button>').join('')
 const visible=jobs.filter(j=>fits(j,filter)),j=visible.find(x=>workflowKey(x)===id||x.attempt_ids?.includes(id))||visible[0]
 $('count').textContent=visible.length+' shown'
 $('list').innerHTML=visible.map(x=>'<button class="item '+(j===x?'on':'')+'" data-id="'+esc(workflowKey(x))+'"><div class=row>'+badge(x.state)+'<time>'+date(overall(x))+'</time></div><b>'+esc(x.workflow_title||x.title)+'</b><small>'+esc(x.project)+' · '+esc(origin(x))+' · '+duration(overall(x))+(x.history?.length?' &middot; '+x.attempt_count+' attempts':'')+'</small></button>').join('')||'<div class=empty>No matching requests</div>'
 $('panel').hidden=!j;if(!j)return
 if(j.attempt_ids?.includes(id)&&id!==workflowKey(j)){id=workflowKey(j);history.replaceState(null,'','#'+id)}
 renderHistory(j)
 if(last!==j.id){selected=-1;last=j.id}
 let i=selected>=0?selected:j.steps.findIndex(s=>s.state==='in-progress')
 if(i<0&&j.waiting)i=j.steps.findIndex(s=>s.state==='queued'&&s.start)
 if(i<0&&j.blocked_at)i=j.steps.findLastIndex(s=>s.name===j.blocked_at&&s.state!=='skipped'&&s.state!=='queued')
 if(i<0)i=j.steps.findLastIndex(s=>s.state!=='skipped'&&s.state!=='queued')
 let x=j.steps[i]||j.steps[0];if(i<0)i=0
 $('head').innerHTML='<div class=row><b>'+esc(j.project)+' / '+esc(origin(j))+(j.profile?' · '+esc(j.profile):'')+'</b>'+badge(j.state)+'</div><h2>'+esc(j.title)+'</h2><small>'+date(overall(j))+' · '+duration(overall(j))+' elapsed · '+j.steps.length+' stages · '+esc(workflowKey(j))+(j.history?.length?'<br><b>Current attempt '+j.attempt_count+'</b> &middot; '+esc(j.id)+' &middot; '+duration(j)+' this attempt':'')+'</small>'
 if(j.outcome)$('head').innerHTML+='<p class="receipt"><strong>Outcome</strong> &middot; '+esc(j.outcome)+(Number.isInteger(j.observed_files)?' &middot; '+j.observed_files+' changed files':'')+'</p>'
 if(j.source==='Environment')$('head').innerHTML+='<p>Next.js content · Node 24 · isolated project environment</p>'
 if(j.question)$('head').innerHTML+='<section style="border-left:4px solid #d59a38;padding:12px"><b>'+esc(j.blocked_at)+' · '+label(j.state)+'</b><p>'+esc(j.question)+'</p>'+(j.state==='needs-input'?'<a style="color:inherit;text-decoration:underline" href="/agents/answer/'+esc(j.id)+'">Answer or close</a> · Separate approval required':j.followup?'<a href="#'+esc(j.followup)+'">View revised workflow</a>':'Closed without execution')+'</section>'
 if(j.question)$('head').innerHTML+='<div><a href="/agents/answer/'+esc(j.id)+'#detail">Question history and answers ↗</a></div>'
 if(j.resolved?.length)$('head').innerHTML+='<p>Verified automatically · '+j.resolved.map((v,i)=>'<a href="/agents/answer/'+esc(j.id)+'-'+i+'#detail">'+esc(v.stage)+'</a>').join(' · ')+'</p>'

 if(j.waiting)$('head').innerHTML+='<div class=muted>Waiting for '+esc(j.waiting.model)+' · '+esc(j.waiting.reason)+' · '+esc(j.waiting.elapsed)+'s</div>'
 if(j.memory)$('head').innerHTML+='<div class=muted>Memory v'+esc(j.memory.version)+' · '+esc(j.memory.notes)+' notes · '+esc(j.memory.recent)+' recent runs'+(j.memory.write_error?' · History save failed':'')+'</div>'
 if(j.architecture){
  const checks=j.steps[1]?.reviews||[],z=checks.at(-1)
  $('head').innerHTML+='<div class=muted>Plan · '+esc(j.architecture.model)+' → '+esc(j.architecture.validator)+' · '+esc(z?.state||'pending')+' · '+checks.length+(checks.length===1?' attempt':' attempts')+'</div>'
 }
 if(j.coordinator){
  const k=j.steps.findLastIndex(t=>t.assignments),a=j.steps[k]?.assignments||[]
  const active=a.find(t=>['in-progress','writing'].includes(t.state))
  $('head').innerHTML+='<div class=row style="margin-top:12px"><strong>Development Coordinator</strong>'+(k>=0?'<button data-i="'+k+'">View assignments · '+a.filter(t=>['done','retained'].includes(t.state)).length+' / '+a.length+'</button>':'Awaiting plan')+'</div><small>'+esc(active?active.role+' · '+active.file:'Backend → Frontend → Tests')+' · '+(j.correction_used?'Correction used':'One correction available')+'</small>'
 }
 if(j.checkpoint){
  const op=j.control
  $('head').innerHTML+='<div style="padding:10px 0">Checkpoint · '+esc(j.checkpoint)+' · Resumes '+(j.resumes||[]).length+'　'+
  (['pause','resume'].includes(op)?'<a style="color:inherit;text-decoration:underline" href="/agents/'+op+'/'+esc(j.id)+'">'+label(op)+' workflow</a>':op==='inspect'?'Inspect partial changes before a new request':op==='pending'?'Pause requested':'')+'</div>'
 }

 $('flow').innerHTML=j.steps.map((s,k)=>{let r=Math.floor(k/3),c=k%3,rev=r%2
 return '<button data-i="'+k+'" aria-pressed="'+(i===k)+'" class="stage '+s.state+(i===k?' on':'')+(c===2?' down':rev?' reverse':'')+'" style="grid-area:'+(r+1)+'/'+(rev?3-c:c+1)+'"><b><span class=icon>'+({done:'✓',failed:'!',queued:'○','in-progress':'●',skipped:'–'}[s.state]||'!')+'</span>'+esc(s.name)+'</b><small>'+String(k+1).padStart(2,'0')+' / '+esc(s.escalation?'↗ '+s.escalation.target:s.model||j.source)+(j.profile&&k>=(j.steps.some(z=>z.name==='Acceptance design')?7:6)?' · Retry':'')+'</small><div class=row>'+badge(s.state)+'<time>'+duration(s)+'</time></div></button>'}).join('')
 journal(j,i)
 let html='<div class=row><h3>'+esc(x.name)+' · '+label(x.state)+'</h3><button id=follow>'+ (selected<0?'Following progress':'Follow progress')+'</button></div><p class=muted>'+esc(j.steps[i-1]?.name||j.source)+' → '+esc(x.name)+' → '+esc(j.steps[i+1]?.name||'Result')+'</p><pre>'+esc(x.output||label(x.state))+'</pre>'
 const events=activity(j)
 if(events.length)html+='<details><summary>Workflow timeline · '+events.length+' events</summary><pre>'+esc(events.map(v=>'Attempt '+v.attempt+' / '+new Date(v.at*1000).toLocaleString()+'  '+v.step+' '+v.role+' · '+v.state+' '+v.model+' '+v.files.join(', ')).join('\n'))+'</pre></details><button id="trace">Download activity log</button>'
 if(x.browser)html+='<section class="panel"><strong>Offline Chromium</strong><p>'+esc(x.browser)+'</p></section>'
 if(Number.isInteger(x.observed_changes))html+='<p>Independently observed in this attempt &middot; '+x.observed_changes+' changed files</p>'
 if(x.obligations)html+='<h3>Owner requirements and checks</h3>'+x.obligations.map(([k,v])=>'<p><b>'+esc(k)+'</b> · '+esc(v)+'</p>').join('')
 if(x.deferred)html+='<p>'+esc(x.deferred)+'</p>'
 if(x.partial_review)html+='<strong>Partial work · release blocked</strong>'
 if(x.assignments)html+='<h3>Assignments in execution order</h3>'+x.assignments.map((r,i)=>'<section style="border-left:4px solid '+(['writing','in-progress'].includes(r.state)?'#00877a':r.state==='failed'?'#bc473d':'#cedbe2')+';padding:10px 14px;margin:9px 0"><div class=row><b>'+(i+1)+' · '+esc(r.role)+' Developer</b>'+badge(r.state)+'</div><p>'+esc(r.file)+' · '+duration(r)+'</p><small>'+esc(r.needs.length?'Requires '+r.needs.join(', '):'No dependencies')+'</small>'+(r.recovery?'<p><b>Recovery · '+esc(r.recovery.kind)+' → '+esc(r.recovery.model)+'</b><br>'+esc(r.recovery.strategy)+'</p>':'')+r.attempts.map((a,i)=>'<p>Attempt '+(i+1)+' · '+esc(a.model||x.model)+' · '+esc(a.state)+(a.diagnosis?' · '+esc(a.diagnosis):'')+(a.reason?' · '+esc(a.reason):'')+' · '+duration(a)+'</p>').join('')+(r.after?'<small>'+esc(r.before)+' → '+esc(r.after)+'</small>':'')+(r.editing||[]).map(e=>'<p>'+esc(e.result)+'</p>').join('')+'</section>').join('')
 if(x.framework)html+='<h3>Repository conventions</h3><p>'+esc(x.framework)+' · '+esc(x.recovery||'Initial plan')+'</p>'
 if(x.metrics)html+='<h3>Loaded Node application files</h3><p>'+esc(x.metrics.lines)+'% lines · '+esc(x.metrics.branches)+'% branches · '+esc(x.metrics.functions)+'% functions</p>'
 if(x.editing?.length)html+='<h3>Editing and recovery</h3><ol>'+x.editing.map(e=>'<li><strong>'+esc(e.method==='Sandbox commit'?'Sandbox write':e.method)+'</strong> · '+esc(e.result)+'</li>').join('')+'</ol>'
 if(x.patch)html+='<h3>Verified exact patch</h3><p>'+esc(x.patch.file)+' · '+esc(x.patch.edits)+(x.patch.edits===1?' replacement · ':' replacements · ')+esc(x.patch.before)+' → '+esc(x.patch.after)+'</p>'
 if(x.coverage?.length)html+='<h3>Test inventory</h3>'+x.coverage.map(c=>'<p>'+esc(c.file)+' · '+esc(c.original)+' → '+esc(c.current)+' tests · '+esc(c.assertions)+' assertions</p>').join('')
 if(x.evidence_files)html+='<p>Diff reviewed · '+esc(x.evidence_files.join(', '))+'</p>'
 if(x.wait_seconds)html+='<p>Capacity wait · '+esc(x.wait_seconds)+'s</p>'
 if(x.specialist)html+='<p>Developer advice · '+esc(x.specialist)+' · '+esc(x.proposal||'checking')+'</p>'
 if(x.regression)html+='<p>'+esc(x.regression.join(' · '))+'</p>'
 if(x.range_check)html+='<p>Four independent date range checks sealed before editing · '+esc(x.range_check)+'</p>'
 if(x.inspected_paths?.length)html+='<details><summary>Planning inventory &middot; '+x.inspected_paths.length+' paths</summary><pre>'+esc(x.inspected_paths.join('\n'))+'</pre></details>'
 if(x.reviews){
  html+='<h3>Independent plan validation</h3><p>'+esc(x.inspected)+' source files inspected · one replan allowed</p><pre>'+esc(JSON.stringify(x.constraints,null,2))+'</pre>'
  html+=x.reviews.map(r=>'<details open><summary>Attempt '+esc(r.attempt)+' · '+esc(r.architect||x.model)+' → '+esc(r.validator)+' · '+esc(r.state)+'</summary><p>'+esc(r.reason||'')+'</p><p>'+esc(r.repair||'')+'</p><pre>'+esc(JSON.stringify(r.checks||{}))+'</pre>'+(r.repair?'<pre>'+esc(r.proposal)+'</pre>':'')+'<pre>'+esc(r.plan||'')+'</pre></details>').join('')
 }
 if(x.escalation){const e=x.escalation;html+='<h3>Automatic escalation</h3><p>'+esc(e.source)+' → '+esc(e.target)+' · '+esc(e.state)+' · '+esc(e.seconds??'…')+' s</p><p>'+esc(e.reason)+'</p>'}
 if(x.session)html+='<small>OpenCode session · '+esc(x.session)+'</small>'
 if(x.calls)html+=x.calls.map(c=>'<details><summary>'+badge(c.state)+' '+esc(c.name)+' · '+duration(c)+'</summary><pre>'+esc(c.output)+'</pre></details>').join('')
 if($('details').dataset.signature!==html){let opened=[...$('details').querySelectorAll('details')].map(e=>e.open);$('details').innerHTML=html;[...$('details').querySelectorAll('details')].forEach((e,i)=>e.open=!!opened[i]);$('details').dataset.signature=html}
}
document.addEventListener('click',e=>{let b=e.target.closest('button');if(!b)return
 if(b.dataset.k)filter=b.dataset.k
 if(b.dataset.id){id=b.dataset.id;history.replaceState(null,'','#'+encodeURIComponent(id));selected=-1}
 if(b.dataset.i!==undefined){selected=Number(b.dataset.i);journalOpen=false}
 if(b.id==='journalToggle')journalOpen=!journalOpen
 if(b.dataset.mode)journalMode=b.dataset.mode
 if(b.id==='decisionExport'){
  const j=data.jobs.find(v=>v.id===last)
  if(!j)return
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify({workflow:workflowKey(j),decisions:decisionRows(j)},null,2)],{type:'application/json'}))
  a.download='decisions-'+workflowKey(j)+'.json'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  return
 }
 if(b.id==='trace'){
 const j=data.jobs.find(v=>v.id===last)
 if(!j)return
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify({id:workflowKey(j),current_attempt:j.id,state:j.state,attempt_ids:j.attempt_ids||[j.id],events:activity(j)},null,2)],{type:'application/json'}))
 a.download='activity-'+workflowKey(j)+'.json'
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 return
 }
 if(b.id==='follow')selected=-1
 draw()})
$('source').onchange=$('q').oninput=draw
async function refresh(){try{let r=await fetch('/agents/data',{cache:'no-store',signal:AbortSignal.timeout(8000)});if(!r.ok)throw Error();data=await r.json();$('info').textContent='Active workspace · '+data.active+'   /   Read only';$('warn').textContent=data.errors.length?'Unavailable history: '+data.errors.join(', '):'';draw();$('live').textContent='● Live · '+new Date().toLocaleTimeString()}catch{$('live').textContent='Disconnected';$('warn').textContent='Updates paused. Last snapshot may be stale.'}finally{setTimeout(refresh,3000)}}refresh()
