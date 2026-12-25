import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
export function fixture(dir=fs.mkdtempSync(path.join(os.tmpdir(),'desk-j5-'))){
 fs.writeFileSync(path.join(dir,'index.html'),`<!doctype html><meta charset="utf-8"><title>J.5 · Signal</title>
<style>body{font:24px system-ui;margin:10%;background:#eef1f7;color:#152239}button{padding:18px;border:0;border-radius:10px;font:inherit;background:#182338;color:white}output{display:block;padding:36px;margin:20px 0;border-radius:18px;color:white;background:var(--signal,#475569)}.broken{background:#475569!important}</style>
<h1>Signal check</h1><button id="go">Activate</button><output id="result">Idle</output>
<script>
const result=document.querySelector('output')
if(location.search==='?broken')result.className='broken'
function activate(){result.style.setProperty('--signal','#007755');result.textContent='Ready';localStorage.setItem('test','1')}
if(localStorage.getItem('test')) activate()
document.querySelector('#go').onclick=activate
</script>`)
 const plan={project:dir,goal:'Activate turns the signal green and persists after reload',steps:[
 {action:'check',selector:'#result',property:'text',expected:'Idle'},
 {action:'click',selector:'#go'},
 {action:'check',selector:'#result',property:'background-color',expected:'rgb(0, 119, 85)'},
 {action:'reload'},
 {action:'check',selector:'#result',property:'text',expected:'Ready'}]}
 fs.writeFileSync(path.join(dir,'plan.json'),JSON.stringify(plan,null,2))
 return plan
}
