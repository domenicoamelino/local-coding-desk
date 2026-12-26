import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import assert from 'node:assert/strict'
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'desk-drag-'))
try{
 const project=path.join(dir,'sample')
 fs.mkdirSync(project)
 process.env.DESK_BROWSER_STATE=dir
 fs.writeFileSync(path.join(dir,'projects.json'),JSON.stringify([{root:fs.realpathSync.native(project)}]))
 fs.writeFileSync(path.join(project,'index.html'),`<style>#col{width:300px;height:80px;background:teal}</style>
 <div id="col"></div><script>
 const col=document.querySelector('#col')
 col.onpointerdown=e=>{const start=e.clientX,w=col.offsetWidth
 col.setPointerCapture(e.pointerId)
 col.onpointermove=v=>col.style.width=w+v.clientX-start+'px'
 col.onpointerup=()=>col.onpointermove=null}
 </script>`)
 const {run}=await import(process.argv[2]||'../browser-kit/run.mjs')
 const drag=dx=>({action:'drag',selector:'#col',dx})
 const width=expected=>({action:'check',selector:'#col',property:'width',expected})
 const result=await run({project,goal:'Drag both ways',steps:[width('300px'),drag(60),width('360px'),drag(-60),width('300px')]})
 assert.equal(result.status,'passed',JSON.stringify(result.errors))
 const failed=await run({project,goal:'Report the original selector error',steps:[{action:'drag',selector:'#missing',dx:20}]})
 assert.equal(failed.status,'failed')
 assert.ok(failed.errors.length)
 assert.ok(failed.errors[0].includes('missing'))
 assert.ok(!failed.errors.join(' ').includes('error is not defined'))
 console.log('Native resize, restore and missing handle diagnostics passed')
}finally{fs.rmSync(dir,{recursive:true,force:true})}
