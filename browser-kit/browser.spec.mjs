import {test,expect} from '@playwright/test'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import http from 'node:http'
import {pathToFileURL} from 'node:url'
import {fixture} from './fixture.mjs'
import {spawnSync,execFile} from 'node:child_process'
import {fileURLToPath} from 'node:url'

const kit=path.dirname(fileURLToPath(import.meta.url))
const home=fs.mkdtempSync(path.join(os.tmpdir(),'desk-unit-'))
const cfg=path.join(home,'opencode.json')
process.env.DESK_BROWSER_STATE=home
process.env.OPENCODE_CONFIG=cfg
function cli(...args){
  const res=spawnSync(process.execPath,['setup.mjs',...args],{cwd:kit,encoding:'utf8',env:{...process.env,DESK_BROWSER_STATE:home,OPENCODE_CONFIG:cfg}})
  return res
}
const plan=fixture()
async function check(input,status){
 const file=path.join(home,'case.json')
 fs.writeFileSync(file,JSON.stringify(input))
 const result=await new Promise(resolve=>execFile(process.execPath,['setup.mjs','check',file],
   {cwd:kit,env:{...process.env,DESK_BROWSER_STATE:home}},
   (err,stdout,stderr)=>resolve({status:err?.code??0,stdout,stderr})))
 expect(result.stdout,result.stderr).not.toBe('')
 expect(result.status,result.stderr).toBe(status==='passed'?0:1)
 const data=JSON.parse(result.stdout)
 expect(data.status).toBe(status)
 return data
}
test('installation preserves providers, permissions and other MCP servers',()=>{
 const orig={permissions:{shell:'ask'},providers:{example:{},minisforum:{models:{'qwen36-opencode:128k':{capabilities:{input:['text']}},'glm-flash-opencode:64k':{capabilities:{input:['text']}}}}},instructions:['local.md'],mcp:{servers:{other:{type:'local',command:['other']}}}}
 fs.writeFileSync(cfg,JSON.stringify(orig))
 for(const op of ['install','install'])expect(cli(op).status).toBe(0)
 const models=JSON.parse(fs.readFileSync(cfg)).providers.minisforum.models
 expect(models['qwen36-opencode:128k'].capabilities.input).toEqual(['text','image'])
 expect(models['glm-flash-opencode:64k'].capabilities.input).toEqual(['text'])
 expect(cli('remove').status).toBe(0)
 expect(JSON.parse(fs.readFileSync(cfg))).toEqual(orig)
})
test('unapproved folders, external origins and unsafe actions are refused',()=>{
 const file=path.join(home,'invalid.json')
 fs.writeFileSync(file,JSON.stringify({...plan,project:kit}))
 expect(cli('check',file).stderr).toContain('not authorized')
 expect(cli('allow',plan.project,'https://example.com').status).toBe(1)
 expect(cli('allow',plan.project).status).toBe(0)
 fs.writeFileSync(file,JSON.stringify({...plan,page:'https://example.com'}))
 expect(cli('check',file).stderr).toContain('authorized relative')
 fs.writeFileSync(file,JSON.stringify({...plan,steps:[{action:'eval'}]}))
 expect(cli('check',file).status).toBe(1)
})
test('visible success, reload, evidence and owner form',async({page})=>{
 expect(cli('allow',plan.project).status).toBe(0)
 const r=await check(plan,'passed')
 await page.goto(pathToFileURL(r.review).href)
 await expect(page.locator('img')).toHaveCount(6)
 expect(await page.locator('img').evaluateAll(a=>a.every(i=>i.naturalWidth>0))).toBe(true)
 await expect(page.locator('select')).toHaveValue('')
 await expect(page.locator('option')).toHaveCount(2)
 await expect(page.locator('body')).toContainText('exploratory only')
 await expect(page.locator('.verified')).toHaveCount(3)
 await page.locator('select').selectOption({label:'Request changes'})
 await page.locator('textarea').fill('Test feedback')
 const pending=page.waitForEvent('download')
 await page.locator('button').click()
 const download=await pending
 expect(JSON.parse(fs.readFileSync(await download.path())).notes).toBe('Test feedback')
})
test('CSS override fails despite successful JS and blocks acceptance',async({page})=>{
 expect(cli('allow',plan.project).status).toBe(0)
 const r=await check({...plan,page:'/?broken'},'failed')
 expect(r.steps[2].actual).toBe('rgb(71, 85, 105)')
 expect(r.steps[4].pass).toBe(true)
 await page.goto(pathToFileURL(r.review).href)
 await expect(page.locator('.fail').first()).toContainText('Failed')
 await expect(page.locator('option')).toHaveCount(2)
})
test('approved loopback, outbound and mutation restrictions',async()=>{
 const requests=[]
 const server=http.createServer((req,res)=>{
   requests.push(req.method)
   res.setHeader('content-type','text/html')
   res.end('<output>Ready</output><script>fetch("/mutate",{method:"POST"}).catch(()=>{});fetch("https://example.invalid").catch(()=>{})</script>')
 })
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve))
 try{
  expect(cli('allow',plan.project,'http://127.0.0.1:'+server.address().port).status).toBe(0)
  const r=await check({...plan,steps:[{action:'check',selector:'output',property:'text',expected:'Ready'}]},'failed')
  expect(r.steps[0].pass).toBe(true)
  expect(requests).toEqual(['GET'])
  expect(r.blocked.length).toBeGreaterThanOrEqual(2)
 }finally{server.close()}
})

test('DOM aliases and actionable invalid tests',async()=>{
 expect(cli('allow',plan.project).status).toBe(0)
 const props={textContent:'Idle',innerText:'Idle',className:'',tagName:'OUTPUT',isVisible:'true',backgroundColor:'rgb(71, 85, 105)'}
 const steps=Object.entries(props).map(([property,expected])=>({action:'check',selector:'#result',property,expected}))
 steps.push({action:'inspect',selector:'#result',property:'style.background'},{action:'check',selector:'#go',property:'type',expected:'submit'})
 const r=await check({...plan,steps},'passed')
 expect(r.steps[6].actual).toContain('rgb(71, 85, 105)')
 const bad=await check({...plan,steps:[{action:'check',selector:'#result',property:'invalidThing',expected:''}]},'failed')
 expect(bad.issues).toContain('invalid-test')
 expect(bad.steps[0].actual).toContain('Unsupported property')
})
test('cropped pixel differences and review evidence',async({page})=>{
 expect(cli('allow',plan.project).status).toBe(0)
 const steps=[{action:'capture',selector:'#result'},plan.steps[1],{action:'compare',selector:'#result',expected:'changed',threshold:70}]
 const r=await check({...plan,steps},'passed')
 expect(r.steps[2].diff.percent).toBeGreaterThan(70)
 expect(r.steps[2].diff.width).toBeLessThan(1280)
 await page.goto(pathToFileURL(r.review).href)
 await expect(page.locator('.verified')).toHaveCount(1)
 await expect(page.locator('img[alt="Changed pixels in pink"]')).toHaveCount(2)
 const bad=await check({...plan,page:'/?broken',steps},'failed')
 expect(bad.steps[2].diff.percent).toBeLessThan(10)
 expect(bad.issues).toContain('assertion-mismatch')
})
test('no implicit images, no duplicate image delivery, new sessions require identity',async()=>{
 expect(cli('allow',plan.project).status).toBe(0)
 const {selectImages,identity}=await import('./vision.mjs')
 const r=await check({...plan,width:1600},'passed')
 expect(r.vision).toBeUndefined()
 const seen=new Set()
 const first=selectImages(r,'smart',seen)
 expect(first.length).toBe(2)
 expect(first[0].data.readUInt32BE(16)).toBeLessThanOrEqual(1280)
 expect(selectImages(r,'smart',seen)).toHaveLength(0)
 await expect(identity(undefined)).rejects.toThrow('identity')
})
test('image grants are opt-in, local, model-bound and revocable',()=>{
 const setup={providers:{fixture:{settings:{baseURL:'https://example.com/v1'},models:{m:{capabilities:{input:['text','image']}}}}}}
 fs.writeFileSync(cfg,JSON.stringify(setup))
 expect(cli('allow',plan.project).status).toBe(0)
 expect(cli('vision',plan.project,'fixture/m').status).toBe(1)
 setup.providers.fixture.settings.baseURL='http://127.0.0.1:11435/v1'
 fs.writeFileSync(cfg,JSON.stringify(setup))
 expect(cli('vision',plan.project,'fixture/m').status).toBe(0)
 expect(cli('list').stdout).toContain('fixture/m')
 expect(cli('vision',plan.project,'off').status).toBe(0)
 expect(cli('list').stdout).not.toContain('fixture/m')
})

test('live session, native dialogs, backdrop, original styles and evidence gating',async({page})=>{
 fs.writeFileSync(cfg,JSON.stringify({providers:{fixture:{settings:{baseURL:'http://127.0.0.1:11435/v1'},models:{m:{capabilities:{input:['text','image']}}}}}}))
 const root=fs.mkdtempSync(path.join(home,'ui-'))
 const file=path.join(root,'index.html')
 const original=`<!doctype html><style>body{background:#050807}#shade{position:fixed;inset:0;background:#ccc}section{margin:100px}</style>
 <button id="open" onclick="document.querySelector('#shade').hidden=false">Open</button>
 <div id="shade" hidden onclick="if(event.target===this)this.hidden=true"><section>Panel</section></div>
 <button id="reset" onclick="if(confirm('Restore?'))document.body.style.background='#050807'">Reset</button>
 <button id="color" onclick="document.body.style.background='#ee148a'">Change</button>`
 fs.writeFileSync(file,original)
 process.env.DESK_BROWSER_STATE=home
 process.env.OPENCODE_CONFIG=cfg
 const {run,persist}=await import('./run.mjs')
 const {baseline}=await import('./baseline.mjs')
 const {issue,receive}=await import('./receipt.mjs')
 const {target}=await import('./paths.mjs')
 const model='fixture/m',id='ses_test',who=async()=>({root:fs.realpathSync.native(root),model})
 const spec={requirements:['color changes','reset matches original'],maxChangedPercent:100}
 expect(cli('allow',root).status).toBe(0)
 const base={project:root,goal:'real browser'}
 const control={id,model}
 const click=selector=>({action:'click',selector})
 const color={action:'check',selector:'body',property:'background-color',expected:'rgb(238, 20, 138)',requirement:1}
 const confirm=answer=>({...click('#reset'),dialog:{type:'confirm',message:'Restore?',answer}})
 const steps=[click('#color'),confirm('dismiss'),color,confirm('accept'),{action:'restore',requirement:2}]
 const final={...base,steps,final:true}
 await expect(run(final)).rejects.toThrow('baseline')
 await baseline(root,spec)
 await expect(run(final)).rejects.toThrow('vision')
 expect(cli('vision',root,model,'smart').status).toBe(0)
 const start=await run({...base,session:'start',steps:[click('#open')]},control)
 expect(start.continuation).toBeTruthy()
 const more=await run({...base,session:'continue',steps:[{action:'check',selector:'#shade',property:'visible',expected:'true'}]},control)
 expect(more.status).toBe('passed')
 const finish={...base,session:'finish',steps:[{action:'backdrop',selector:'#shade'},{action:'check',selector:'#shade',property:'visible',expected:'false'}]}
 await expect(run(finish,{id:'ses_other',model})).rejects.toThrow('matching')
 expect((await run(finish,control)).status).toBe('passed')
 await expect(run(finish,control)).rejects.toThrow('matching')
 const unexpected=await run({...base,steps:[click('#reset')]})
 expect(unexpected.issues).toContain('unexpected-dialog')
 const incomplete=await run({...final,steps:[click('#color'),color]})
 expect(incomplete.completion.reasons.join()).toContain('Missing assertion 2')
 fs.writeFileSync(file,original.replace('background:#050807','background:#0d1220'))
 const bad=await run(final)
 expect(bad.baseline.diff.changed).toBeGreaterThan(0)
 expect(bad.completion.reasons).toContain('Original computed styles changed')
 fs.writeFileSync(file,original)
 const r=await run(final)
 expect(r.status,JSON.stringify(r.errors)).toBe('passed')
 expect(r.dialogs.map(d=>d.answer)).toEqual(['dismiss','accept'])
 expect(r.baseline.diff.changed).toBe(0)
 expect(r.completion.status).toBe('incomplete')
 const image=fs.readFileSync(path.join(path.dirname(r.review),r.after))
 r.vision={images:[r.after],mode:'smart',model}
 const images=[{data:image.toString('base64')}]
 issue(r,images,id,root)
 expect(r.ticket).toBeTruthy()
 const {PNG}=await import('pngjs')
 const png=PNG.sync.read(Buffer.from(images[0].data,'base64'))
 const code=Array.from({length:5},(_,i)=>{
 const mask=[[12,2],[26,12],[26,35],[12,47],[2,35],[2,12],[12,24]].reduce((m,[x,y],bit)=>m+(png.data[((png.height-55+y)*png.width+10+i*39+x)*4]===0?1<<bit:0),0)
 return [63,6,91,79,102,109,125,7,127,111].indexOf(mask)
 }).join('')
 const args={ticket:r.ticket,code,observation:'The background is dark again.'}
 await expect(receive(args,'ses_wrong',who)).rejects.toThrow('session')
 const done=await receive(args,id,who)
 expect(done.completion.status).toBe('ready for owner review')
 await expect(receive(args,id,who)).rejects.toThrow('ticket')
 persist(done)
 await page.goto(pathToFileURL(r.review).href)
 await page.locator('select').selectOption({label:'Accept visual result'})
 await page.locator('button').click()
 await expect(page.locator('output')).toContainText('Review each observation')
 expect(target(root).vision.model).toBe(model)
})

