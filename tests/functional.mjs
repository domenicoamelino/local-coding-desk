import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import assert from 'node:assert/strict'
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'desk6L-'))
process.env.DESK_BROWSER_STATE=dir
const {run}=await import('../browser-kit/run.mjs')
const {baseline}=await import('../browser-kit/baseline.mjs')
const project=path.join(dir,'project')
fs.mkdirSync(project)
fs.writeFileSync(path.join(dir,'projects.json'),JSON.stringify([{root:fs.realpathSync.native(project)}]))
const click=(selector='#go')=>({action:'click',selector})
const check=(expected,selector='output',property='text')=>({action:'check',selector,property,expected,requirement:1})
const repeat=(count,...steps)=>({action:'repeat',count,steps})
const state=(action='captureState')=>({action,name:'s',selector:'output',property:'text',...(action==='compareState'?{relation:'same',requirement:1}:{})})
async function exercise(goal,script,steps,issue,html='',delta='',visual={}){
 const write=x=>fs.writeFileSync(path.join(project,'index.html'),'<button id="go">Go</button><output>0</output><button id="back">Back</button>'+html+x+'<script>let n=0,o=document.querySelector("output");'+script+'</script>')
 write('')
 await baseline(project,{requirements:[goal]},visual)
 write(delta)
 const r=await run({project,goal,steps},{contract:true})
 const b=r.baseline
 assert(b,JSON.stringify(r.errors))
 const verdict=b.changes.length||b.diff.percent>0?'visual':r.issues[0]||r.status
 console.log(goal,verdict,r.steps.length)
 assert.equal(verdict,issue)
 return r
}
try{
 const inc='go.onclick=()=>o.textContent=++n;'
 const mismatch='assertion-mismatch'
 await exercise('counter',inc,[repeat(3,click(),check('{{i}}')),click(),check('3')],mismatch)
 await exercise('cancel','back.onclick=()=>o.textContent=document.querySelector("input").value',[state(),{action:'fill',selector:'input',value:'42'},click('#back'),state('compareState')],mismatch,'<input>')
 await exercise('persistence',inc,[click(),check('1'),{action:'reload'},check('1')],mismatch)
 await exercise('drag alignment','go.onpointerdown=()=>document.onpointermove=()=>go.style.width="120px"',[{action:'drag',selector:'#go',dx:40},check('120px','#go','width'),check('120px','#back','width')],mismatch)
 await exercise('theme',inc,[click(),check('1')],'visual','','<style>body{background:blue}</style>',{expected:['#go']})
 const history='let h=[];go.onclick=()=>{h.push(n);if(h.length>20)h.shift();o.textContent=++n};back.onclick=()=>o.textContent=n=h.pop();'
 const steps=[repeat(21,state(),click(),check('{{i}}')),repeat(20,click('#back'),state('compareState')),check('1')]
 await exercise('duplicate',history.replace('h.push(n)','h.push(n,n)'),steps,mismatch)
 const good=await exercise('correct',history,steps,'passed','','<button id="extra">Extra</button>',{expected:['#extra'],protected:['#go']})
 assert.equal(good.steps.filter(x=>x.action==='compareState'&&x.pass).length,20)
 await exercise('bad selector',inc,[click('#missing'),check('1')],'selector-or-visibility')
}finally{fs.rmSync(dir,{recursive:true,force:true})}
