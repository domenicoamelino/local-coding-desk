// Standard short-context Astra reference. Never used for billing or approval.
let savingsScope='This change', savingsCache=90
function costSummary(flows,cache){
 const expert={input:0,output:0,calls:0},local={input:0,output:0,calls:0}
 let missing=0,seconds=0,verified=0,delivered=0
 const models=new Map()
 for(const f of flows){
   const meter=f.expertMeter||expertUsage(f)
   expert.input+=meter.input;expert.output+=meter.output
   expert.calls+=f.changeBudget?.calls??meter.calls??0
   missing+=Number(meter.missing||0)
   const attempts=f.attempts||[]
   let runtime=0
   for(const a of attempts){
     runtime+=a.duration||0
     const u=a.localUsage
     if(!u){if(a.duration)missing++;continue}
     local.input+=u.input;local.output+=u.output;local.calls+=u.calls
     missing+=u.missing||0
     if(a.duration&&!u.calls)missing++
   }
   seconds+=runtime
   if(!attempts.some(a=>a.duration!=null))continue
   const model=f.developer||'Unknown'
   const row=models.get(model)||{changes:0,seconds:0,verified:0,delivered:0}
   row.changes++;row.seconds+=runtime
   if(f.evidence?.passed===true||f.ownerResult?.passed===true){row.verified++;verified++}
   if(f.deliveryConfirmed){row.delivered++;delivered++}
   models.set(model,row)
 }
 function price(m,pct){
   const cached=m.input*pct/100
   const ordinary=m.input-cached
   m.usd=(8*ordinary+.4*cached+40*m.output)/1e6
   m.credits=(200*ordinary+10*cached+1000*m.output)/1e6
 }
 price(expert,0);price(local,cache)
 const full=local.usd+expert.usd
 return {reference:'GPT-6.3 Astra standard',cache,changes:flows.length,expert,local,full,avoided:local.usd,
   reduction:full?100*local.usd/full:null,missing,seconds,verified,delivered,models:Object.fromEntries(models)}
}
function verificationPanel(s,f){if(f.verification){
   const v=f.verification, box=el('details',null,s,'acceptancePanel')
   box.open=v.mode==='Automatic'||!!f.plan&&!f.approved
   const latest=v.attempts.find(a=>a.job===f.job), done=latest?.checks.filter(x=>x.checked&&!x.failed).length||0
   el('summary','Functional verification / '+v.mode+' / '+done+' of '+(f.plan?.baseline?.requirements?.length||0)+' checked successfully',box)
   if(v.mode==='Automatic'&&!current?.viewOnly)button(box,'Pause automatic corrections',()=>api('/pause-cycle',{id:f.id}),'secondary')
   el('p','Expert usage / '+v.usage.map(x=>x.phase+' '+x.tokens+' tokens ($'+((x.input*8+x.output*40)/1e6).toFixed(3)+' ref.)').join(' / '),box)
   for(const [i,title] of (f.plan?.baseline?.requirements||[]).entries()){
     const row=el('details',null,box), check=latest?.checks[i]
     el('summary',(check?.failed?'FAIL':check?.checked?'PASS':'PENDING')+' / AC'+(i+1)+' / '+title,row)
     for(const a of v.attempts){
       const x=a.checks[i]
       if(x)el('p',a.job+' / '+x.checked+' checks / '+x.failed+' failed '+(x.issue||'')+(x.step?' / step '+x.step:'')+(x.iteration?' / iteration '+x.iteration:'')+(x.actual!=null?' / expected '+x.expected+', got '+x.actual:''),row)
     }
   }
   if(f.messages?.length)el('p','Expert / '+f.messages.at(-1).result.message,box)
   for(const a of v.attempts)el('p',a.job+' / unexpected pixels '+(a.visual?.unexpected??'unavailable')+' / '+a.issues.join(', '),box)
   el('p','Screenshots are under Attempts. A passing assertion alone does not certify the full Build.',box)
 }
}
function costPanel(s,f){
 const box=el('details',null,s,'deskCosts')
 const summary=el('summary','Cost & Savings',box)
 const controls=el('div',null,box,'row')
 const scope=choice(controls,['This change','Today','This month','All history'])
 scope.setAttribute('aria-label','Cost period');scope.value=savingsScope
 const label=el('label','Assumed cached Developer input ',controls)
 const cache=choice(label,['0%','50%','80%','90%','95%'])
 cache.value=savingsCache+'%'
 const body=el('div',null,box)
 function draw(){
   savingsScope=scope.value;savingsCache=parseInt(cache.value,10)
   const now=new Date()
   const start=new Date(now.getFullYear(),now.getMonth(),savingsScope==='Today'?now.getDate():1)
   const flows=savingsScope==='This change'?[f]:current.flows.filter(x=>savingsScope==='All history'||x.created*1000>=start)
   const r=costSummary(flows,savingsCache)
   const money=n=>'$'+n.toFixed(n<1?3:2)
   const pct=r.reduction==null?'—':r.reduction.toFixed(1)+'%'
   summary.textContent='Cost & Savings · '+savingsScope+' · '+money(r.avoided)+' estimated API usage avoided'+(r.missing?' · partial':'')
   body.replaceChildren()
   const cards=el('div',null,body,'cards')
   for(const [name,value,note] of [['Expert equivalent',money(r.expert.usd),r.expert.credits.toFixed(2)+' credits'],['All OpenAI estimate',money(r.full),(r.expert.credits+r.local.credits).toFixed(2)+' credits'],['Estimated savings',money(r.avoided),pct+' of comparable usage'],['Completed job time',(r.seconds/60).toFixed(1)+' min',r.changes+' changes']]){
     const card=el('div',null,cards,'stat')
     el('small',name,card);el('strong',value,card);el('small',note,card)
   }
   function table(headers,rows){
     const t=el('table',null,el('div',null,body,'meterScroll'))
     const tr=el('tr',null,t)
     for(const h of headers)el('th',h,tr)
     for(const row of rows){const line=el('tr',null,t);for(const v of row)el('td',v,line)}
   }
   table(['Role','Calls','Input tokens','Output tokens','USD equivalent'],[['Expert',r.expert],['Local Developer',r.local]].map(([k,v])=>[k,v.calls,v.input.toLocaleString(),v.output.toLocaleString(),money(v.usd)]))
   if(Object.keys(r.models).length)table(['Developer','Changes with finished jobs','Minutes','Checks passed','Delivery rate'],Object.entries(r.models).map(([m,v])=>[m,v.changes,(v.seconds/60).toFixed(1),v.verified,v.delivered+'/'+v.changes+' · '+Math.round(100*v.delivered/v.changes)+'%']))
   if(r.missing)el('p','Partial estimate · '+r.missing+' missing or incomplete usage records.',body,'over')
   el('p','GPT-6.3 Astra standard reference per million tokens · $8 input / $0.40 cached / $40 output. Expert input assumed uncached. Same token volume, excluding electricity. Actual subscription charges and alternative model behaviour can differ.',body)
   el('p','Grouped by change creation date on this device. Counts reported replies across attempts. Delivery means a confirmed final sync, separate from verification.',body)
 }
 scope.onchange=cache.onchange=draw;draw()
}

function trafficPanel(s,f,copy,stage){
 const seconds=n=>n==null?'Pending':Math.round(n*10)/10+' s'
 const attempts=f.attempts||[]
 const messages=f.messages||[]
 const tokens=expertUsage(f),expert=tokens.seconds
 const duration=attempts.reduce((a,m)=>a+(m.duration||0),0)
 const startedAt=f.events?.find(x=>x.stage==='start')?.time
 const elapsed=startedAt&&!f.report&&f.approved?Math.max(0,Date.now()/1000-startedAt):0
 const events=f.events||[]
 const newest=events.at(-1)
 const status=f.repair?.problem?'Check repair':stage

 displayLive(s,f)
 const grid=el('div',null,s,'cards')
 for(const [label,value] of [['Current state',status.replaceAll('_',' ')],['Expert time',seconds(expert)],['Total job time',seconds(duration+elapsed)],['Build attempts',attempts.filter(x=>x.status!=='awaiting approval').length]]){
  const card=el('div',null,grid,'stat')
  el('small',label,card);el('strong',value,card)
  if(label==='Expert time'){
   const n=x=>x.toLocaleString()
   el('div',n(f.changeBudget?.used??tokens.total)+(f.changeBudget?' / '+n(f.changeBudget.limit):'')+' OpenAI tokens'+(tokens.missing?' · partial':''),card,'expertTokens')
   if(f.changeBudget)el('small',f.changeBudget.calls+' calls · '+n(f.changeBudget.remaining)+' available'+(f.changeBudget.reserved?' · '+f.changeBudget.reserved+' reserved':''),card)
   el('small',n(tokens.input)+' input · '+n(tokens.output)+' output',card)
  }
 }
 verificationPanel(s,f)
 costPanel(s,f)
 if(!current?.viewOnly&&!['frozen','stopping'].includes(f.lifecycle?.state))advicePanel(s,f)
 if(newest)el('p','Last event · '+newest.stage+' · '+new Date(newest.time*1000).toLocaleString(),s)
 if(f.recovery)el('p','Recovered · '+f.recovery.source+' · '+f.recovery.reason,s)
 const rows=el('details',null,s)
 el('summary','Attempts, timing and browser previews',rows)
 if(!attempts.length)el('p','No local Build yet.',rows)
 for(const [i,t] of attempts.entries()){
   el('h3','#'+(i+1)+' · '+t.status+' · '+t.id,rows)
   el('p','Proposed '+new Date(t.created*1000).toLocaleString()+' · Runtime '+seconds(t.duration),rows)
   el('code','LCD_HOME/runs/'+t.id+'/project',rows)
   const grid=el('div',null,rows,'previews')
   for(const name of t.pictures){
    const link=el('a',null,grid)
    link.target='_blank';link.rel='noopener'
    const img=el('img',null,link);img.loading='lazy';img.alt=name;frame(img,'/picture/'+f.id+'/'+t.id+'/'+name,true)
    el('small',name.split('/').pop(),link)
   }
 }
 if(current?.viewOnly)return
 const report={costEstimate:costSummary([f],savingsCache),request:f.id,project:f.project,goal:f.goal,created:new Date(f.created*1000),status,
   expert:f.model,developer:f.developer,expertSeconds:expert,expertUsage:tokens,expertAssessments:[...(f.earlierAdvice||[]),...(f.diagnostic?.history||[])],finishedJobSeconds:duration,
   attempts,decisions:messages,clarifications:f.answers,recovery:f.recovery,issue:f.failure||f.repair?.problem,events,
   checks:f.report,evidence:f.evidence,geometry:f.geometry,transfer:copy?.status}
 const bar=el('div',null,s,'exportBar')
 for(const format of ['json','txt']){
   const b=el('button','Download '+format.toUpperCase(),bar,'secondary')
   b.onclick=()=>{
    const text=format==='json'?JSON.stringify(report,null,2):Object.entries(report).filter(([,v])=>v!=null).map(([k,v])=>k.toUpperCase()+'\n'+(typeof v==='object'?JSON.stringify(v,null,2):v)).join('\n\n')
    const url=URL.createObjectURL(new Blob([text],{type:'text/plain'}))
    const link=document.createElement('a');link.href=url;link.download='desk-'+f.id+'.'+format;link.click()
    setTimeout(()=>URL.revokeObjectURL(url),2000)
   }
 }
}
function repairPanel(s,r,send){
 el('h3','Plan needs measurable browser checks',s)
 el('p',r.problem,s)
 if(r.corrected){button(s,'Import corrected plan',()=>send('/import'));return}
 if(!r.text){el('p','Correction unavailable. Review the saved plan and start a fresh request. No Build started.',s);return}
 el('p','One correction is available. Review the full text below before sharing it.',s)
 showEstimate(s,r.estimate)
 el('pre',r.text,s)
 if(r.estimate?.over)return
 const allow=check(s,'Share this corrected request with the Expert using ChatGPT')
 button(s,'Request one correction',()=>{
   if(!allow.checked)throw Error('Confirm sharing the repair request first.')
   return send('/repair',{repair:r.digest,consent:true})
 })
}

function progress(f){
 const ev=f.events||[],stages=['baseline','developer','syntax','verify']
 const started=stages.filter(k=>ev.some(x=>x.stage===k))
 const failed=['blocked','interrupted','incomplete'].includes(f.report?.status)
 const latest=started.at(-1)
 const steps=['Plan','Browser setup','Develop','Verify','Review']
 let i=0,who='Owner · review Expert request',mode='waiting'
 if(f.phase==='plan'&&f.sent)who=f.repair?.problem?'Owner · resolve plan checks':'Owner · check saved Expert decision'
 if(f.phase==='owner_approval'){
   i=1;who='Owner · approve Build'
   if(f.approved){
     mode='active'
     if(latest==='developer')i=2
     if(['syntax','verify'].includes(latest))i=3
     who=['','Minisforum · preparing original page',f.developer+' · OpenCode on Minisforum','Minisforum · independent tests'][i]
     if(ev.at(-1)?.stage==='waiting'){who='Minisforum · waiting for capacity';mode='waiting'}
     if(failed){mode='failed';who='Stopped · '+(f.failure||f.report.status)}
     else if(f.report){i=4;mode='waiting';who='Owner · prepare review'}
   }
 }else if(f.phase==='review'){i=4;who='Owner · review evidence before ChatGPT'}
 else if(f.phase==='accepted'||f.phase==='accepted_unverified'){i=5;who=f.phase==='accepted'?'Owner accepted · check laptop sync':'Owner accepted with unverified checks';mode=f.phase==='accepted'?'done':'waiting'}
 else if(f.phase==='rejected'){who='Rejected by owner';mode='failed'}
 else if(f.phase==='owner_review'){i=5;who='Expert accepted · check delivery';mode='done'}
 else if(f.phase==='question'){i=f.runs.length?4:0;who='Waiting for your input · '+(i?'Review':'Plan')}
 else if(f.phase!=='plan'){who='Stopped · '+f.phase;mode='failed'}
 if(f.ownerChoice&&!f.ownerChoice.draft&&f.phase==='owner_approval'){who=f.ownerChoice.passed?'Checks passed · choose how to finish':'Checks incomplete · owner decision required'}
 if(f.ownerChoice?.draft){i=4;mode='waiting';who='Owner decision · previous Build complete, proposed Build not started'}
 if(f.diagnostic?.mode==='timeout'&&f.phase==='owner_approval'){i=3;mode='waiting';who=(f.report?.visual_pending?'Browser checks passed · owner visual review pending':'Verification incomplete · Expert assessment available')+(f.phase==='accepted_unverified'?' · accepted unverified':'')}
 if(['frozen','stopping'].includes(f.lifecycle?.state)){mode='waiting';who=f.lifecycle.state==='frozen'?'Frozen · saved work retained':'Stopping · waiting for worker exit'}
 return {steps,i,who,mode}
}
function displayLive(s,f){
 const host=el('div',null,s,'liveDesk');host.id='liveDesk'
 const {steps,i,who,mode}=progress(f)
 const label=el('div',who,host,'who '+mode);label.id='who';label.setAttribute('role','status')
 const row=el('div',null,host,'pipeline')
 steps.forEach((name,n)=>{
   const failed=n===3&&f.phase==='review'&&f.evidence?.passed===false
   const step=el('span',null,row,failed?'failed':n<i?'done':n===i?mode:'')
   el('b',String(n+1).padStart(2,'0')+' /',step)
   step.append(name)
   step.setAttribute('aria-label',name+' · '+(failed?'failed':n<i?'complete':n===i?mode:'pending'))
 })
 const split=el('div',null,host,'inspect')
 const task=el('div',null,split,'task')
 const heading=el('div',null,task,'row')
 el('small','Task',heading)
 const body=el('div',null,task,'taskBody')
 el('p',f.goal,body)
 const counts=Object.values(f.fileCounts||{}).filter(Boolean)
 if(counts.length){
   const totals=el('div',null,body,'counts')
   el('b','+'+counts.reduce((sum,c)=>sum+c[0],0),totals)
   el('i','−'+counts.reduce((sum,c)=>sum+c[1],0),totals)
 }
 task.append(label)
 const budget=el('div','',task,'deskBudget')
 const warning=el('div','',task,'deskWarning')
 warning.setAttribute('role','status')
 const card=el('div',null,split,'stream')
 const top=el('div',null,card,'row')
 el('small','Live stream',top)
 const stats=el('small','',top,'resources')
 const feed=el('pre',null,card,'terminal')
 feed.textContent='Waiting for runtime data…'
 feed.tabIndex=0
 feed.setAttribute('aria-label','OpenCode live output')
 card.classList.toggle('live',mode==='active')
 const events=f.events||[]
 const replies=events.filter(x=>x.stage==='model_reply')
 const usage=replies.filter(x=>x.usage?.prompt_tokens).at(-1)
 const turns=replies.filter(x=>x.usage?.completion_tokens&&x.seconds>0)
 const count=events.filter(x=>x.stage==='inference').length
 const rate=turns.length?(turns.reduce((a,x)=>a+x.usage.completion_tokens,0)/turns.reduce((a,x)=>a+x.seconds,0)).toFixed(1):null
 async function poll(){
  if(!host.isConnected)return
  try{
   const r=await api('/live/'+f.id)
   if(!host.isConnected||!r)return
   const age=t=>Math.max(0,Math.floor((r.now||Date.now()/1000)-t))+'s'
   label.textContent=r.work?r.work[0]+' · '+age(r.work[1]):who
   if(!r.work&&f.diagnostic?.mode==='intervention'&&!f.diagnostic.used&&(f.diagnostic.due||f.diagnostic.metrics.signal)){
     label.textContent+=' · Expert help available below'
   }
   label.className='who '+(r.work?'active':mode)

   if(i<steps.length)row.children[i].className=r.work?'active':mode
   card.classList.toggle('live',!!r.work||mode==='active')
   const dt=events.at(-1)?.time
   const start=events.find(x=>x.stage==='start')
   const developer=events.find(x=>x.stage==='developer')
   const ended=events.some(x=>['end','interrupted'].includes(x.stage))
   const developing=developer&&!events.some(x=>x.stage==='stage_end'&&x.role==='developer')&&!ended
   const left=(t,limit)=>new Date(Math.max(0,Math.ceil(limit-Math.max(0,r.now-t.time)))*1000).toISOString().slice(11,19)
   const clocks=['Requests '+count]
   if(start&&!ended&&r.jobLimit)clocks.push('Job left '+left(start,r.jobLimit))
   if(developing&&r.developerLimit)clocks.push('Developer left '+left(developer,r.developerLimit))
   if(developing&&f.diagnostic?.mode==='intervention'&&f.diagnostic.checkpoint_seconds&&r.now)
     clocks.push('Expert checkpoint in '+left(developer,f.diagnostic.checkpoint_seconds))
   budget.textContent=clocks.join(' · ')
   warning.textContent=developing&&r.repeats>=5?'Possible loop · '+r.repeats+' identical tool calls. Work continues.':''
   resources(r,count,usage?.usage.prompt_tokens||'—',rate)
   stats.textContent=dt?'Last event '+age(dt)+' ago':''
   const lines=r.console.map(x=>(typeof x.time==='number'?new Date(x.time).toLocaleTimeString()+'  ':'')+x.text)
   if(!lines.length)lines.push(!count?'No local inference recorded for this attempt.':'Waiting for OpenCode output…')
   const follow=feed.scrollTop+feed.clientHeight>=feed.scrollHeight-32
   const text=lines.join('\n\n')
   if(feed.textContent!==text){feed.textContent=text;if(feed.dataset.keep){feed.scrollTop=Number(feed.dataset.keep);delete feed.dataset.keep}else if(follow)feed.scrollTop=feed.scrollHeight}
  }catch{
   label.className='who waiting';label.textContent='Monitoring disconnected'
   if(i<steps.length)row.children[i].className='waiting'
   card.classList.remove('live');stats.textContent='Retrying…'
  }
  if(host.isConnected)setTimeout(poll,3000)
 }
 poll()
}

function previewAttempt(s,f,attempt){
 const box=el('details',null,s,'appPreview')
 el('summary','Application preview · saved browser frames',box)
 const frames=attempt.pictures
 const select=el('select',null,box)
 select.setAttribute('aria-label','Preview frame')
 for(const name of frames){
   const label=name.startsWith('resize-preview/')?({'before.png':'Before drag','after.png':'Expanded','original.png':'Restored'})[name.split('/')[1]]:name
   el('option',label,select).value=name
 }
 const a=el('a',null,box);a.target='_blank';a.rel='noopener'
 const img=el('img',null,a);img.alt='Open captured page at full size';img.loading='lazy'
 select.onchange=()=>frame(img,'/picture/'+f.id+'/'+attempt.id+'/'+select.value)
 select.value=frames.find(n=>n==='resize-preview/after.png')||frames.find(n=>n.endsWith('/after.png'))||frames[0]
 select.onchange()
 el('p','Click to enlarge. These are isolated browser captures. No project scripts run in the Desk.',box)
}
function detailMeasurements(s,info){
 const names=['Before drag','Expanded','Restored']
 const grid=el('div',null,s,'cards')
 info.measurement.samples.forEach((v,i)=>{
   const card=el('div',null,grid,'stat')
   el('strong',names[i],card)
   el('p','Column '+v.width+' px · Long label '+(v.label??'unknown')+' px',card)
   el('small',v.aligned?'Row boundaries aligned':'Alignment unconfirmed',card)
 })
 if(info.label_note)el('p',info.label_note,s)
 if(info.proposed_checks)el('p','Check correction proposed. The drag distances and original requirements are retained. The next Build still needs approval.',s)
}
