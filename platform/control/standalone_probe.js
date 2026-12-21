// Trusted CDP driver. Application bytes are only served to the disposable browser.
const cp=require('node:child_process'),fs=require('node:fs'),http=require('node:http')
const spec=JSON.parse(process.argv[1])
let fault=false,check='startup'
const server=http.createServer((req,res)=>{
 const name=req.url.split('?')[0].slice(1)||'index.html'
 if(name==='favicon.ico'){res.writeHead(204);return res.end()}
 if(!spec.files.includes(name)||req.method!=='GET'){
  fault=true;res.writeHead(404);return res.end()
 }
 res.setHeader('content-type',name.endsWith('.html')?'text/html; charset=utf-8':name.endsWith('.css')?'text/css':'text/javascript')
 res.end(fs.readFileSync('/site/'+name))
})
server.listen(0,'127.0.0.1',async()=>{
 const child=cp.spawn('/ms-playwright/chromium_headless_shell-1194/chrome-linux/headless_shell',['--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--user-data-dir=/tmp/b','--remote-debugging-pipe','about:blank'],{stdio:['ignore','ignore','ignore','pipe','pipe']})
 let seq=0,buf='',pending=new Map(),sessionId
 child.stdio[4].setEncoding('utf8').on('data',d=>{
  let lines=(buf+d).split('\0');buf=lines.pop()
  for(let line of lines){let msg=JSON.parse(line);if(msg.method==='Runtime.exceptionThrown'||msg.method==='Network.loadingFailed'&&!msg.params.canceled)fault=true
   if(msg.method==='Page.javascriptDialogOpening')send('Page.handleJavaScriptDialog',{accept:false}).catch(()=>{fault=true})
   if(pending.has(msg.id)){pending.get(msg.id)(msg);pending.delete(msg.id)}}
 })
 const send=async(method,params={})=>{
  const id=++seq
  const answer=await new Promise(resolve=>{pending.set(id,resolve);child.stdio[3].write(JSON.stringify({id,method,params,sessionId})+'\0')})
  if(answer.error)throw Error(method);return answer.result
 }
 const evaluate=async expression=>(await send('Runtime.evaluate',{expression,returnByValue:true})).result.value
 const until=async expr=>{for(let i=0;i<60;i++){if(await evaluate(expr))return;await new Promise(resolve=>setTimeout(resolve,100))}throw Error('Missing fixture')}

 const wait=ms=>new Promise(r=>setTimeout(r,ms))
 const requireCheck=x=>{if(!x)throw Error('check')}
 const address='http://127.0.0.1:'+server.address().port+'/'
 async function target(){
  const {targetId}=await send('Target.createTarget',{url:'about:blank'})
  sessionId=(await send('Target.attachToTarget',{targetId,flatten:true})).sessionId
  return sessionId
 }
 async function ready(){
  await until("document.readyState==='complete' && document.body && document.body.innerText.trim().length>0")
  await wait(350)
  requireCheck(!fault)
 }
 async function click(sel){
  const pt=await evaluate('(()=>{let e=document.querySelector('+JSON.stringify(sel)+');e.scrollIntoView({block:"center"});let r=e.getBoundingClientRect();return r.width&&r.height?{x:r.x+r.width/2,y:r.y+r.height/2}:null})()')
  requireCheck(pt)
  for(const type of ['mousePressed','mouseReleased'])await send('Input.dispatchMouseEvent',{...pt,type,button:'left',clickCount:1})
  await wait(130)
 }
 async function sample(){
  const {data}=await send('Page.captureScreenshot',{format:'png'})
  const saved=sessionId
  sessionId=canvas
  const result=await send('Runtime.evaluate',{awaitPromise:true,returnByValue:true,expression:
   '(async()=>{const img=new Image();img.src="data:image/png;base64,'+data+'";await img.decode();const c=document.createElement("canvas");c.width=32;c.height=24;const ctx=c.getContext("2d");ctx.imageSmoothingQuality="high";ctx.drawImage(img,0,0,32,24);return Array.from(ctx.getImageData(0,0,32,24).data).filter((_,i)=>i%4!==3)})()'})
  sessionId=saved
  const pixels=result.result.value
  requireCheck(pixels?.length===2304&&Math.max(...pixels)-Math.min(...pixels)>2)
  return pixels
 }
 async function view(width,height){
  await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<600})
  await wait(250)
  const metrics=await evaluate('({controls:[...document.querySelectorAll("button,input,select,textarea,a[href]")].filter(x=>x.getClientRects().length&&!x.disabled).length,overflow:Math.max(0,document.documentElement.scrollWidth-innerWidth)})')
  requireCheck(metrics)
  return {...metrics,pixels:await sample()}
 }
 const panel='[data-theme-panel]'
 const visible='!!document.querySelector("[data-theme-panel]")?.getClientRects().length'
 async function open(){
  if(!await evaluate(visible))await click('[data-theme-open]')
  await until(visible)
 }
 async function apply(){
  requireCheck(await evaluate(visible))
  await click('[data-theme-apply]')
  await until('!('+visible+')')
  await wait(350)
 }
 const colors=()=>evaluate("JSON.stringify([...document.querySelectorAll('body,body *')].slice(0,1200).filter(e=>e.getClientRects().length&&!e.closest('[data-theme-panel]')).map(e=>{let s=getComputedStyle(e);return [s.color,s.backgroundColor,s.borderColor,s.backgroundImage]}))")
 async function reload(){
  await send('Page.reload',{ignoreCache:true});await wait(300);await ready()
 }
 async function upload(file){
  await open()
  const {root}=await send('DOM.getDocument')
  const {nodeId}=await send('DOM.querySelector',{nodeId:root.nodeId,selector:'input[type=file][data-theme-import]'})
  requireCheck(nodeId)
  await send('DOM.setFileInputFiles',{nodeId,files:[file]})
  await wait(250)
  if(await evaluate(visible))await apply()
 }
 let canvas
 try{
  canvas=await target()
  await target()
  await send('Runtime.enable')
  await send('Page.enable')
  await send('Network.enable')
  await send('Page.navigate',{url:address})
  check='initial render and resources'
  await ready()
  check='desktop rendering'
  const result={ok:true,desktop:await view(1280,800)}
  check='mobile rendering'
  result.mobile=await view(390,844)
  await send('Emulation.clearDeviceMetricsOverride')
  await send('Emulation.setDeviceMetricsOverride',{width:1280,height:800,deviceScaleFactor:1,mobile:false})
  await wait(300)
  if(spec.gantt){
   check='Gantt date navigation'
   const html="document.querySelector('#chart').innerHTML"
   const chart=await evaluate(html)
   const position="document.querySelector('#scroller').scrollLeft"
   const left=await evaluate(position)
   requireCheck(chart?.length>20)
   await click('#nextBtn');await wait(400)
   requireCheck(await evaluate(html)!==chart||await evaluate(position)!==left)
   await click('#prevBtn')
   check='Gantt workstream dialog'
   await click('#addStream')
   await until("!!document.querySelector('#cancelBtn').getClientRects().length")
   await click('#cancelBtn')
   await until("!document.querySelector('#cancelBtn').getClientRects().length")
   result.gantt=true
  }
  if(spec.theme&&!spec.baseline){
   // Date navigation can change the number of week cells. Compare theme
   // colors from the same initial chart state on both sides of reload.
   if(spec.gantt)await reload()
   check='theme selector and presets'
   const before=await colors()
   await open()
   requireCheck(await evaluate("document.querySelectorAll('[data-theme-preset]').length")>=2)
   await click('[data-theme-preset]');await apply()
   if(await colors()===before){
    await open()
    await evaluate("document.querySelectorAll('[data-theme-preset]')[1].click()")
    await apply()
   }
   const preset=await colors()
   requireCheck(preset&&preset!==before)
   result.theme=true
   if(spec.transfer){
    check='JSON export'
    fs.mkdirSync('/tmp/download')
    await send('Browser.setDownloadBehavior',{behavior:'allowAndName',downloadPath:'/tmp/download'})
    await open();await click('[data-theme-export]');await wait(450)
    const files=fs.readdirSync('/tmp/download')
    requireCheck(files.length===1)
    const path='/tmp/download/'+files[0]
    requireCheck(fs.statSync(path).size<128000)
    const data=JSON.parse(fs.readFileSync(path,'utf8'))
    requireCheck(data&&typeof data==='object'&&!Array.isArray(data))
    fs.renameSync(path,'/tmp/theme.json')
   }
   if(spec.custom){
    check='custom color'
    await open()
    requireCheck(await evaluate("(()=>{const e=document.querySelector('input[type=color][data-theme-color]');e.value='#45bc87';for(const type of ['input','change'])e.dispatchEvent(new Event(type,{bubbles:true}));return true})()"))
    await apply()
    requireCheck((await colors()).includes('69, 188, 135'))
    result.custom=true
   }
   if(spec.persist){
    check='theme persistence'
    const applied=await colors()
    await reload();requireCheck(applied===await colors())
    result.persist=true
   }
   if(spec.transfer){
    check='JSON round trip'
    if(!spec.custom){await open();await evaluate("document.querySelectorAll('[data-theme-preset]')[1].click()");await apply()}
    if(!spec.custom&&await colors()===preset){await open();await click('[data-theme-preset]');await apply()}
    requireCheck(await colors()!==preset)
    await upload('/tmp/theme.json')
    requireCheck(await colors()===preset)
    check='malformed JSON preservation'
    fs.writeFileSync('/tmp/broken.json','{')
    await upload('/tmp/broken.json')
    requireCheck(await colors()===preset)
    for(const [name,value] of [['wrong JSON shape',[]],['invalid theme color',JSON.parse(fs.readFileSync('/tmp/theme.json','utf8'),(k,v)=>typeof v==='string'&&/^#[a-f0-9]{3,8}$/i.test(v)?'#zzzzzz':v)]]){
     check=name+' preservation'
     fs.writeFileSync('/tmp/invalid.json',JSON.stringify(value))
     await upload('/tmp/invalid.json')
     requireCheck(await colors()===preset)
     if(spec.persist){await reload();requireCheck(await colors()===preset)}
    }
    result.transfer=true
   }
  }
  check='uncaught exception or missing resource'
  requireCheck(!fault)
  console.log(JSON.stringify(result))
 }catch{console.log(JSON.stringify({ok:false,check}))}
 finally{child.kill('SIGKILL');server.closeAllConnections();server.close()}
})
