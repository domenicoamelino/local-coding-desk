const cp=require('node:child_process'),fs=require('node:fs'),http=require('node:http'),assert=require('node:assert/strict')
const category=process.argv[1]
const rows=[{id:1,cents:1234,category,day:'2028-02-29',description:'Boundary fixture'}]
const server=http.createServer((req,res)=>{
 if(req.url==='/app.js'){res.setHeader('content-type','text/javascript');return res.end(fs.readFileSync('/fixture/app.js'))}
 if(req.url==='/api/expenses'){res.setHeader('content-type','application/json');return res.end(JSON.stringify({items:rows,months:{'2028-02':1234}}))}
 res.setHeader('content-type','text/html;charset=utf-8');res.end('<div id="root"></div><script src="/app.js"></script>')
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
  await send('Page.navigate',{url:'http://127.0.0.1:'+server.address().port})
  await until("!!document.querySelector('input[type=month]')")
  let choices=await evaluate("Array.from(document.querySelectorAll('select[name=category] option'),o=>o.value)")
  for(const name of new Set(['Food','Travel','Home','Other',category]))assert(choices.includes(name))
  await evaluate("(()=>{const el=document.querySelector('input[type=month]');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(el,'2028-02');el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}))})()")
  await until("document.querySelector('article')?.textContent.includes('Boundary fixture')")
  const data=await evaluate("({total:document.querySelector('h1').textContent,rows:Array.from(document.querySelectorAll('aside section'),s=>[s.querySelector('span').textContent,s.querySelector('b').textContent])})")
  assert.equal(data.total,'€12.34')
  assert.equal(data.rows.filter(r=>r[0]===category&&r[1]==='€12.34').length,1)
  assert.equal(data.rows.reduce((n,r)=>n+Number(r[1].replace('€','')),0),12.34)
  console.log('PASS browser')
 }catch{console.log('FAIL browser');process.exitCode=1}
 finally{child.kill('SIGKILL');server.closeAllConnections();server.close()}
})
