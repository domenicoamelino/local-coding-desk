const cp=require('node:child_process'),assert=require('node:assert/strict')
const fixture=process.argv[1]==='fixture',errors=[],start=Date.now()
;(async()=>{
 const child=cp.spawn('/ms-playwright/chromium_headless_shell-1194/chrome-linux/headless_shell',['--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--user-data-dir=/tmp/b','--remote-debugging-pipe','about:blank'],{stdio:['ignore','ignore','ignore','pipe','pipe']})
 let seq=0,buf='',pending=new Map(),sessionId
 child.stdio[4].setEncoding('utf8').on('data',d=>{
  let lines=(buf+d).split('\0');buf=lines.pop()
  for(let line of lines){let msg=JSON.parse(line);if(msg.method==='Runtime.exceptionThrown'||msg.method==='Runtime.consoleAPICalled'&&msg.params.type==='error')errors.push('runtime');if(pending.has(msg.id)){pending.get(msg.id)(msg);pending.delete(msg.id)}}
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
  await send('Runtime.enable')
  await send('Page.enable')
  const base='http://127.0.0.1:3000/'
  await send('Page.navigate',{url:base})
  await until("location.port==='3000' && document.readyState==='complete' && document.body.innerText.trim().length>0")
  const links=await evaluate("[...new Set(Array.from(document.links,a=>a.href).filter(x=>new URL(x).origin===location.origin))].slice(0,12)")
  assert(Array.isArray(links)&&links.length<=12)
  for(const href of links){
   const u=new URL(href)
   assert(u.origin===new URL(base).origin)
   const r=await fetch(u,{redirect:'manual',signal:AbortSignal.timeout(3000)})
   assert(r.ok)
   await r.body.cancel()
  }
  for(const width of [1366,390]){
   await send('Emulation.setDeviceMetricsOverride',{width,height:830,deviceScaleFactor:1,mobile:width<500})
   await until("document.documentElement.scrollWidth<=window.innerWidth+2")
   if(fixture){
    await until("document.body.innerText.includes('Markdown rendered successfully.') && document.body.innerText.includes('MDX result 42')")
    assert(await evaluate("getComputedStyle(document.body).backgroundColor==='rgb(249, 247, 240)'"))
   }
  }
  if(fixture){
   await until("!!window.next?.router?.isReady")
   await evaluate("document.querySelector('button').click()")
   await until("document.body.innerText.includes('JavaScript hydrated')")
   assert(links.includes(base+'about.html'))
  }
  const gl=await evaluate("!!document.createElement('canvas').getContext('webgl2')")
  assert.equal(errors.length,0)
  console.log('PASS desktop and mobile · '+links.length+' links · '+(Date.now()-start)+' ms · WebGL '+(gl?'available':'unavailable'))
 }catch(e){console.error('FAIL',String(e.stack).split('\n')[1]);process.exitCode=1}
 finally{child.kill('SIGKILL')}
})()
