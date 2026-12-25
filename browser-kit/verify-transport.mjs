// Isolated transport smoke test. Never targets a real checkout.
import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import http from 'node:http'
import {spawn,spawnSync} from 'node:child_process'
import {randomBytes,randomInt} from 'node:crypto'
import {kit} from './paths.mjs'
import {configPath} from './vision.mjs'
const live=process.argv[2]==='--live'
const receipt=live&&process.argv.includes('--receipt')
const mismatch=process.argv[2]==='--mismatch'
const model=live?process.argv[3]:'fixture/vtest'
const [provider,id]=model.split('/')
const base=fs.mkdtempSync(path.join(os.tmpdir(),'desk-j7-'))
const dir=path.join(base,'page'),cfg=path.join(base,'session.json')
fs.mkdirSync(dir)
const code=String(randomInt(10000,99999))
fs.writeFileSync(path.join(dir,'index.html'),`<!doctype html><title>Signal</title><style>body{background:white}canvas{display:block}</style><canvas width="440" height="160"></canvas><script>const c=document.querySelector('canvas').getContext('2d');c.font='bold 110px Arial';c.fillText('${code}',55,114)</script>`)
let child
const env={...process.env,OPENCODE_SERVER_USERNAME:'opencode',OPENCODE_SERVER_PASSWORD:randomBytes(32).toString('hex'),XDG_CONFIG_HOME:base,OPENCODE_CONFIG:cfg,DESK_BROWSER_STATE:path.join(base,'state')}
let received=false
const mock=http.createServer(async(req,res)=>{
  let raw=''
  for await(const b of req)raw+=b
  const body=JSON.parse(raw), tool=body.tools?.find(x=>x.function.name==='desk_playwright_validate')
  
  const first=tool&&!body.messages.some(m=>m.role==='tool')
  if(raw.includes('data:image/png;base64,'))received=true
  const args={project:dir,goal:'Read a synthetic canvas',page:'/',steps:[{action:'capture',selector:'canvas'},{action:'check',selector:'canvas',property:'visible',expected:'true'}]}
  const delta=first?{role:'assistant',tool_calls:[{index:0,id:'call_probe',type:'function',function:{name:tool.function.name,arguments:JSON.stringify(args)}}]}:{role:'assistant',content:'Done'}
  res.writeHead(200,{'Content-Type':'text/event-stream'})
  for(const [d,f] of [[delta,null],[{},first?'tool_calls':'stop']])res.write('data: '+JSON.stringify({id:'chatcmpl-demo',object:'chat.completion.chunk',created:Math.floor(Date.now()/1000),model:id,choices:[{index:0,delta:d,finish_reason:f}]})+'\n\n')
  res.end('data: [DONE]\n\n')
})
if(!live)await new Promise(resolve=>mock.listen(0,'127.0.0.1',resolve))
const config=live?JSON.parse(fs.readFileSync(configPath(),'utf8')):{providers:{fixture:{package:'@opencode/ai/providers/openai-compatible',name:'Fixture',settings:{baseURL:'http://127.0.0.1:'+mock.address().port+'/v1'},models:{vtest:{name:'vtest',capabilities:{input:['text','image'],output:['text'],tools:true}}}}}}
if(live){
  const p=config.providers[provider]
  if(!p?.models[id]||!/^http:\/\/127\.0\.0\.1:\d+\/v1$/.test(p.settings.baseURL))throw Error('Use an existing local provider')
  config.providers={[provider]:{...p,models:{[id]:p.models[id]}}}
  config.providers[provider].models[id].capabilities.input=['text','image']
}
config.mcp={servers:{desk_playwright:{type:'local',command:[process.execPath,path.join(kit,'server.mjs')],environment:{DESK_BROWSER_STATE:env.DESK_BROWSER_STATE,OPENCODE_CONFIG:cfg},codemode:false}}}
config.instructions=[path.join(kit,'AGENTS.md')]
fs.writeFileSync(cfg,JSON.stringify(config),{mode:0o600})
function setup(...args){
 const p=spawnSync(process.execPath,['setup.mjs',...args],{env,cwd:kit,encoding:'utf8'})
 if(p.status!==0)throw Error(p.stderr)
}
try{
 setup('allow',dir)
 if(mismatch){
   config.providers.fixture.models.other=config.providers.fixture.models.vtest
   fs.writeFileSync(cfg,JSON.stringify(config))
 }
 setup('vision',dir,mismatch?'fixture/other':model,'smart')
 if(receipt){
   const spec=path.join(base,'requirements.json')
   fs.writeFileSync(spec,JSON.stringify({requirements:['Canvas is visible']}))
   setup('baseline',dir,spec)
 }
 const prompt=receipt?'Isolated vision receipt test. Call only desk_playwright_validate then desk_playwright_observe. Project '+dir+' page / goal Verify canvas. Set final true. Use steps array [{"action":"capture","selector":"canvas"},{"action":"check","selector":"canvas","property":"visible","expected":"true","requirement":1}]. The image contains large digits and smaller footer digits. Give observe the ticket from validate and the five SMALL FOOTER digits as code. Include the LARGE digits and a visual description in observation. Finish with the large digits. Do not use any other tools.': 'Synthetic image delivery test. Call only desk_playwright_validate once with project '+dir+' page / goal Read canvas. Steps: capture selector canvas, then check selector canvas property visible expected "true". Read the five digits in the returned screenshot. Reply with just the digits or UNAVAILABLE. Never inspect files or use other tools.'
 child=spawn('opencode',['serve','--hostname','127.0.0.1','--port','0'],{cwd:dir,env,stdio:['ignore','pipe','pipe'],windowsHide:true})
 child.stderr.resume()
 const address=await new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(Error('Server startup timeout')),20000)
    child.stdout.on('data',d=>{
      const url=d.toString().match(/http:\/\/127\.0\.0\.1:\d+/)?.[0]
      if(url){clearTimeout(timer);resolve(url)}
    })
 })
 const api=address+'/api/mcp'
 if((await fetch(api)).status!==401)throw Error('Missing local server authentication')
 const headers={Authorization:'Basic '+Buffer.from('opencode:'+env.OPENCODE_SERVER_PASSWORD).toString('base64')}
 for(let n=0;;n++){
   const r=await fetch(api,{headers})
   if(!r.ok)throw Error('Startup '+r.status)
   const {data}=await r.json()
   if(data.some(x=>x.name==='desk_playwright'&&x.status.status==='connected'))break
   if(n>=150||data.some(x=>x.status.status==='failed'))throw Error('Browser tools not connected: '+JSON.stringify(data))
   await new Promise(resolve=>setTimeout(resolve,400))
 }
 const p=spawn('opencode',['run','--server',address,'--agent','build','--model',model,'--title','Desk J7 isolated visual transport',prompt],{cwd:dir,env,timeout:360000})
 p.stdin.end()
 let answer=''
 p.stdout.on('data',d=>{answer+=d;process.stdout.write(d)})
 p.stderr.on('data',d=>process.stderr.write(d))
 const status=await new Promise(resolve=>p.on('close',resolve))
 const runs=path.join(env.DESK_BROWSER_STATE,'runs')
 if(!fs.existsSync(runs))throw Error('No MCP run recorded. Verify the server connected before the first turn.')
 const result=JSON.parse(fs.readFileSync(path.join(runs,fs.readdirSync(runs).at(-1),'result.json')))
 console.log({status,stubReceivedImage:live?undefined:received,vision:result.vision,review:result.review,matched:live?answer.includes(code):undefined})
 if(receipt){
   console.log(result.completion,result.receipt)
   if(!result.receipt?.observation.includes(code)||result.completion.status!=='ready for owner review')process.exitCode=1
 }
 if(mismatch){
    if(status!==0||received||result.vision.images.length||!result.vision.reason?.includes('matching'))process.exitCode=1
 }else if(status!==0||!result.vision.images.length||!(live?answer.includes(code):received))process.exitCode=1
}finally{
 child?.kill()
 mock.close()
 setup('forget',dir)
 fs.unlinkSync(cfg)
}
