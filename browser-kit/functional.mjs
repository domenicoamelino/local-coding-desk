import fs from 'node:fs'
import path from 'node:path'
import {PNG} from 'pngjs'
import {inspect,InvalidTest} from './observations.mjs'

export function expand(steps){
 const out=[]
 for(const s of steps){
  if(s.action!=='repeat'){out.push(s);continue}
  if(!Number.isInteger(s.count)||s.count<1||s.count>50||!s.steps?.length||out.length+s.count*s.steps.length>320)throw new InvalidTest('Invalid repetition')
  for(let i=1;i<=s.count;i++)for(const child of s.steps){
   const x={...child,iteration:i}
   for(const k of ['value','expected','selector'])if(x[k])x[k]=x[k].replaceAll('{{i}}',String(i))
   out.push(x)
  }
 }
 if(!out.length||out.length>320)throw new InvalidTest('Invalid operation count')
 return out
}
export async function readValue(page,s){
 if(s.property==='count')return String(await page.locator(s.selector).count())
 if(s.property==='storage')return page.evaluate(key=>localStorage.getItem(key),s.selector)
 return inspect(page,s)
}
export async function stateCheck(page,s,stacks,row){
 const value=await readValue(page,s)
 if(value===null)throw new InvalidTest('Missing state key')
 const key=s.name+'|'+s.property
 if(!stacks.has(key))stacks.set(key,[])
 const list=stacks.get(key)
 if(s.action==='captureState'){list.push(value);return}
 if(!list.length)throw new InvalidTest('Missing state')
 const before=list.pop()
 const numeric=v=>/^-?\d+(\.\d+)?(px)?$/.test(v)?parseFloat(v):NaN
 row.expected=s.relation
 row.pass=({same:value===before,changed:value!==before,increased:numeric(value)>numeric(before),decreased:numeric(value)<numeric(before)})[s.relation]===true
 row.actual=value===before?'same':'changed'
 if(s.property!=='storage'&&Number.isFinite(numeric(value)))row.actual=value
}

export async function regions(page,policy){
 const boxes=[]
 for(const [kind,list] of Object.entries(policy))for(const selector of list){
  const l=page.locator(selector)
  if(await l.count()>1)throw new InvalidTest('Use unique visual selectors')
  const box=await l.count()?await l.boundingBox():null
  if(!box&&kind==='protected')throw new InvalidTest('Missing protected region')
  if(box)boxes.push({kind,selector,...box})
 }
 return boxes
}
export function visual(dir,result,original,latest){
 const a=PNG.sync.read(fs.readFileSync(path.join(dir,'original.png')))
 const b=PNG.sync.read(fs.readFileSync(path.join(dir,result.before)))
 const {width:w,height:h}=a
 if(w!==b.width||h!==b.height)throw new InvalidTest('Viewport changed')
 const mask=new Uint8Array(w*h)
 for(const box of [...original,...latest].sort((a,b)=>Number(a.kind==='protected')-Number(b.kind==='protected'))){
  for(let y=Math.max(0,Math.floor(box.y));y<Math.min(h,box.y+box.height);y++)
   mask.fill(box.kind==='protected'?0:box.kind==='dynamic'?2:1,y*w+Math.min(w,Math.max(0,Math.floor(box.x))),y*w+Math.min(w,Math.max(0,Math.ceil(box.x+box.width))))
 }
 let excluded=0,unexpected=0
 for(let i=0;i<mask.length;i++){
  if(mask[i]===1){excluded++;continue}
  if(mask[i]===2)excluded++
  for(let c=0;c<4;c++)if(Math.abs(a.data[4*i+c]-b.data[4*i+c])>(mask[i]===2?12:0)){unexpected++;break}
 }
 if(excluded>w*h*.35)throw new InvalidTest('Approved regions cover over 35% of viewport')
 const d=result.baseline.diff
 Object.assign(d,{rawPercent:d.percent,excluded,unexpected,percent:100*unexpected/(w*h)})
}
