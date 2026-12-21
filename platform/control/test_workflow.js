// Run inside the isolated browser image with traffic.html and traffic.js in /fixture.
const cp=require('node:child_process'),fs=require('node:fs'),http=require('node:http'),assert=require('node:assert/strict')
const row=i=>({id:String(i).padStart(20,'0'),state:'answered',source:'SMARTINI',project:'sample',title:'Theme',start:100*i,end:100*i+50,question:'Preference?',answer:'Blue <img src=x>',blocked_at:'Architect',steps:[{name:'Architect',state:'needs-input',output:'Private naming'}],timeline:[{at:100*i,role:'Architect',files:[],state:'needs-input'}]})
const rows=Array.from({length:7},(_,i)=>row(i+1))
for(const [k,r] of rows.entries()){
 r.steps[0].decision_view={role:'Architect',state:'needs-input',at:r.start,recorded:k===6,
  purpose:'Review the plan',reason:'Input required <img src=x>',handoff:'Owner decision',evidence:['2 files']}
}
const job={...rows[6],outcome:'Verification incomplete. <img>',observed_files:1,state:'needs-input',history:rows.slice(0,6),attempt_count:7,attempt_ids:rows.map(r=>r.id),workflow_id:row(1).id,workflow_start:100,workflow_source:'SMARTINI',source:'Owner clarification'}
const server=http.createServer((req,res)=>{
 if(req.url==='/agents/data')return res.end(JSON.stringify({jobs:[job],errors:[],active:'sample',time:800}))
 const js=req.url==='/agents/app.js'
 res.setHeader('content-type',js?'text/javascript':'text/html;charset=utf-8')
 res.end(fs.readFileSync('/fixture/traffic.'+(js?'js':'html')))
})
server.listen(0,'127.0.0.1',async()=>{
 const child=cp.spawn('/ms-playwright/chromium_headless_shell-1194/chrome-linux/headless_shell',['--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--user-data-dir=/tmp/b','--remote-debugging-pipe','about:blank'],{stdio:['ignore','ignore','ignore','pipe','pipe']})
 let seq=0,buf='',pending=new Map(),sessionId
 child.stdio[4].setEncoding('utf8').on('data',d=>{
  let lines=(buf+d).split('\0');buf=lines.pop()
  for(let line of lines){let msg=JSON.parse(line);if(pending.has(msg.id)){pending.get(msg.id)(msg);pending.delete(msg.id)}}
 })
 const send=async(method,params={})=>{
  const id=++seq
  const answer=await new Promise(resolve=>{pending.set(id,resolve);child.stdio[3].write(JSON.stringify({id,method,params,sessionId})+'\0')})
  if(answer.error)throw Error(method);return answer.result
 }
 const evaluate=async expression=>(await send('Runtime.evaluate',{expression,returnByValue:true})).result.value
 const until=async expr=>{for(let i=0;i<60;i++){if(await evaluate(expr))return;await new Promise(resolve=>setTimeout(resolve,100))}throw Error('Missing fixture')}
 try{
  const {targetId}=await send('Target.createTarget',{url:'about:blank'})
  sessionId=(await send('Target.attachToTarget',{targetId,flatten:true})).sessionId

  await send('Page.navigate',{url:'http://127.0.0.1:'+server.address().port+'/agents/#'+row(3).id})
  await until("document.getElementById('live')?.textContent.includes('Live')")
  assert.equal(await evaluate("document.querySelector('.receipt').textContent.includes('Verification incomplete')"),true)
  assert.equal(await evaluate("document.querySelectorAll('.receipt img').length"),0)
  assert.equal(await evaluate('location.hash'),'#'+row(1).id)
  assert.equal(await evaluate("document.querySelectorAll('.item').length"),1)
  assert.equal(await evaluate("document.querySelectorAll('#attempts > details > details').length"),6)
  assert.equal(await evaluate("document.querySelectorAll('#attempts img').length"),0)
  assert.equal(await evaluate("document.querySelector('#head a').pathname"),'/agents/answer/'+row(7).id)
  await evaluate("document.querySelector('#attempts summary').click();document.querySelector('#attempts details details summary').click();draw()")
  assert.equal(await evaluate("document.querySelectorAll('#attempts details[open]').length"),2)
  assert.equal(await evaluate("activity(data.jobs[0]).length"),7)
  assert.equal(await evaluate("document.querySelectorAll('#journal img').length"),0)
  assert.equal(await evaluate("decisionRows(data.jobs[0]).length"),7)
  await evaluate("document.querySelector('#journalToggle').click()")
  assert.equal(await evaluate("document.querySelectorAll('#journal .entry').length"),7)
  await evaluate("document.querySelector('[data-mode=attention]').click()")
  assert.equal(await evaluate("document.querySelectorAll('#journal .entry').length"),7)
  await evaluate("window.extracted=null;URL.createObjectURL=b=>{b.text().then(x=>window.extracted=JSON.parse(x));return 'about:blank'};HTMLAnchorElement.prototype.click=()=>{};document.querySelector('#decisionExport').click()")
  await until("window.extracted?.decisions.length===7")
  assert.equal(await evaluate("JSON.stringify(extracted).includes('Private naming')"),false)
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true})
  assert.equal(await evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth"),true)
  const next={...job,...row(8),attempt_count:8,history:rows,attempt_ids:[...job.attempt_ids,row(8).id],state:'in-progress',end:0,question:null,control:'pause',checkpoint:'Architect'}
  next.steps=[{name:'Developer',state:'in-progress',start:800,decision_view:{role:'Developer',state:'in-progress',at:800,purpose:'Edit',reason:'Pending',handoff:'In progress',recorded:true,evidence:[]}}]
  Object.assign(job,next)
  await evaluate('refresh()')
  await until("!!document.querySelector('#head a[href*=pause]')")
  assert.equal(await evaluate("document.querySelector('#head a').pathname"),'/agents/pause/'+row(8).id)
  assert.equal(await evaluate("document.querySelectorAll('#head a[href*=answer]').length"),0)
  assert.equal(await evaluate("location.hash"),'#'+row(1).id)
  assert.equal(await evaluate("document.querySelectorAll('#journal .entry').length"),7)
  await evaluate("document.querySelector('[data-mode=role]').click()")
  assert.equal(await evaluate("document.querySelectorAll('#journal .entry').length"),1)
  await evaluate("document.querySelector('.stage').click()")
  assert.equal(await evaluate("document.querySelector('#journal').innerText.includes('Pending')"),true)
  console.log('PASS decision filtering, export, active stage refresh, mobile width and escaping')
  console.log('PASS Chromium legacy URL, grouped history, escaping, expand, refresh and current controls')
 }catch(e){console.error(e);process.exitCode=1}finally{child.kill();server.close()}
})
