import fs from 'node:fs'
import path from 'node:path'
import {spawnSync} from 'node:child_process'
import {z} from 'zod'
import {state,target,registry,roots,kit} from './paths.mjs'
import {delta} from './pixels.mjs'

const spec=z.object({
 maxChangedPercent:z.number().min(0).max(100).default(0),
 page:z.string().default('/'),width:z.number().int().min(320).max(1600).default(1280),
 selectors:z.array(z.string().min(1).max(200)).max(12).default([]),
 requirements:z.array(z.string().trim().min(1).max(140)).min(1).max(15),
}).strict()
// Resolve outside the selected checkout. GitHub Desktop can provide Git on Windows.
function executable(){
 if(process.platform!=='win32')return 'git'
 const desktop=path.join(process.env.LOCALAPPDATA||'','GitHubDesktop')
 const dirs=(process.env.PATH||'').split(';').filter(x=>path.isAbsolute(x))
 if(path.isAbsolute(desktop)&&fs.existsSync(desktop)){
  for(const name of fs.readdirSync(desktop).filter(n=>/^app-[0-9.]+$/.test(n)).sort((a,b)=>b.localeCompare(a,'en',{numeric:true})))
   dirs.push(path.join(desktop,name,'resources/app/git/cmd'))
 }
 return dirs.map(d=>path.join(d,'git.exe')).find(f=>fs.existsSync(f))
}
const gitPath=executable()
function git(root,...args){
 if(!gitPath)return null
 const p=spawnSync(gitPath,['--no-optional-locks','-c','core.fsmonitor=false','-C',root,...args],{cwd:kit,encoding:'utf8',timeout:5000,windowsHide:true})
 return p.status===0?p.stdout.trim():null
}
export function revision(root){
 const head=git(root,'rev-parse','--verify','HEAD')
 const changes=git(root,'status','--porcelain','--untracked-files=normal')
 return {head,dirty:changes===null?null:!!changes,changedFiles:changes?.split('\n').filter(Boolean).length}
}
export async function styles(page,selectors){
 const values=[]
 for(const selector of selectors){
  const el=page.locator(selector)
  if(await el.count()!==1||!await el.isVisible())throw Error('Baseline needs one visible element for '+selector)
  const props=await el.evaluate(node=>{
   const s=getComputedStyle(node)
   return [s.backgroundColor,s.backgroundImage.slice(0,256),s.color,s.fontFamily,s.fontSize]
  })
  values.push({selector,props})
 }
 return values
}
export async function baseline(project,input,visual){
 const opts=spec.parse(input),grant=target(project)
 if(new Set(opts.requirements).size!==opts.requirements.length)throw Error('Duplicate requirement')
 const selectors=[...new Set(['body',...opts.selectors])]
 const source=revision(grant.root)
 const {run}=await import('./run.mjs')
 const r=await run({project,page:opts.page,width:opts.width,goal:'Pre-edit baseline',steps:[{action:'capture'}]}, {record:selectors,visual})
 if(r.status==='failed'||!r.initial)throw Error('No baseline saved. '+r.errors.join(' ')+' '+r.review)
 const entry={...opts,visual,regions:r.regions,selectors,source,run:path.basename(path.dirname(r.review)),styles:r.initial}
 const list=roots(),item=list.find(x=>x.root===grant.root&&x.url===grant.url)
 if(!item)throw Error('Project authorization changed')
 item.baseline=entry
 fs.writeFileSync(registry,JSON.stringify(list,null,2),{mode:0o600})
 return {source,review:r.review,requirements:opts.requirements}
}
export function compareBaseline(r,b,dir,opts){
 if(!b)return
 if(b.page!==opts.page||b.width!==opts.width||!r.fresh)throw Error('Use a fresh call at the baseline path and width')
 if(!/^[\w.-]+$/.test(b.run)||b.run.startsWith('.'))throw Error('Invalid baseline reference')
 fs.copyFileSync(path.join(state,'runs',b.run,'before.png'),path.join(dir,'original.png'))
 r.baseline={maxChangedPercent:b.maxChangedPercent,source:b.source,run:b.run,requirements:b.requirements,
  changes:b.styles.filter((x,n)=>JSON.stringify(x)!==JSON.stringify(r.initial[n])),
  diff:delta(dir,'original.png',r.before,'baseline-diff',0)}
}
export function assess(r){
 const reasons=[]
 const b=r.baseline
 if(!b)reasons.push('Missing matched pre-edit baseline')
 if(b){
  if(b.changes.length)reasons.push('Original computed styles changed')
  if(b.diff.percent>b.maxChangedPercent)reasons.push('Initial pixels changed. Owner must review the difference.')
  b.requirements.forEach((description,n)=>{
   if(!r.steps.some(x=>x.requirement===n+1&&x.pass===true&&['check','compare','restore','compareState'].includes(x.action)))
    reasons.push('Missing assertion '+(n+1)+' · '+description)
  })
 }
 if(r.status!=='passed')reasons.push('Browser assertions incomplete or failed')
 if(!r.vision?.images?.length)reasons.push('No authorized screenshot delivered')
 if(!r.receipt)reasons.push('Awaiting image code and visual observation')
 r.completion={status:reasons.length?'incomplete':'ready for owner review',reasons}
}
