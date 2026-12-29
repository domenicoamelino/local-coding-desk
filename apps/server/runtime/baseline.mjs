import fs from 'node:fs'
import {baseline} from '/opt/kit/baseline.mjs'
fs.writeFileSync('/evidence/projects.json',JSON.stringify([{root:'/project'}]),{flag:'wx'})
console.log(await baseline('/project',JSON.parse(fs.readFileSync('/request/baseline.json')),fs.existsSync('/request/visual.json')?JSON.parse(fs.readFileSync('/request/visual.json')):undefined))
