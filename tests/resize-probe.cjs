// Exercise the same measurement script with disposable Edge pages.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const root=fs.mkdtempSync(path.join(os.tmpdir(),'resize-probe-'))
async function test(cap){
 const page=path.join(root,'index.html')
 fs.writeFileSync(page,`<style>body{--w:300px}#header,.taskname{width:var(--w);height:32px}.taskname{display:flex}.name{white-space:nowrap;overflow:hidden;max-width:${cap}}</style>
 <div id="header">Heading</div><div class="chartrow"><div class="taskname"><span class="name">Short</span></div></div>
 <script>const h=document.querySelector('#header')
 h.onpointerdown=e=>{const x=e.clientX,w=h.offsetWidth;h.setPointerCapture(e.pointerId)
 h.onpointermove=v=>document.body.style.setProperty('--w',w+v.clientX-x+'px')
 h.onpointerup=()=>h.onpointermove=null}</script>`)
 const src=fs.readFileSync(path.resolve(__dirname,'../apps/server/resize.cjs'),'utf8')
  .replace('/opt/kit/node_modules/playwright','../browser-kit/node_modules/playwright')
  .replace('chromiumSandbox:true',"channel:'msedge',chromiumSandbox:true")
  .replace('file:///project/index.html',pathToFileURL(page).href)
  .replace('file:///project/',pathToFileURL(root).href+'/')
  .replace('/out/',root.replaceAll('\\','/')+'/')
  .replace('console.log(JSON.stringify(out))','return out')
  .replace(';(async()=>',';return (async()=>')
 const fn=new Function('require','process',src)
 const result=await fn(require,{argv:['',JSON.stringify({handle:'#header',column:'#header',dx:100,original:'#other'})]})
 assert.equal(result.originalMatches,0)
 assert.deepEqual(result.samples.map(x=>x.width),[300,400,300])
 assert(result.samples.every(x=>x.aligned))
 assert.deepEqual(result.samples.map(x=>x.label),cap==='200px'?[200,200,200]:[300,400,300])
}
;(async()=>{try{await test('200px');await test('100%');console.log('Fixed and flexible long-label measurements passed')}finally{fs.rmSync(root,{recursive:true,force:true})}})().catch(e=>{console.error(e);process.exitCode=1})
