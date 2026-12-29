import fs from 'node:fs'
import {run} from '/opt/kit/run.mjs'
const r=await run(JSON.parse(fs.readFileSync('/request/checks.json')),{contract:fs.existsSync('/request/visual.json')})
const b=r.baseline
if(r.status!=='passed'||!b||b.changes.length||b.diff.percent>b.maxChangedPercent||
 b.requirements.some((_,i)=>!r.steps.some(x=>x.pass===true&&x.requirement===i+1))){
 console.error('Independent checks incomplete',r.status,r.errors)
 process.exitCode=1
}
console.log(r.review)
