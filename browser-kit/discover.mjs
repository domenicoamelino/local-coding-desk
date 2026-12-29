import fs from 'node:fs'
import {run} from './run.mjs'
fs.writeFileSync('/evidence/projects.json',JSON.stringify([{root:'/project'}]),{flag:'wx'})
const r=await run({project:'/project',goal:'Local discovery',steps:[{action:'capture'}]},{discover:true})
console.log(JSON.stringify({...r.discovery,errors:r.errors.length,blocked:r.blocked.length}))
