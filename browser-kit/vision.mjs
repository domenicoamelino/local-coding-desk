import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import {createHash} from 'node:crypto'
import {canonical,state,target} from './paths.mjs'
import {downsize} from './pixels.mjs'

export const configPath=()=>process.env.OPENCODE_CONFIG||path.join(process.env.XDG_CONFIG_HOME||path.join(os.homedir(),'.config'),'opencode','opencode.json')
export function endpoint(model) {
  const [provider,id,extra]=model.split('/')
  const cfg=JSON.parse(fs.readFileSync(configPath(),'utf8').replace(/^\uFEFF/,''))
  const p=cfg.providers?.[provider]
  if(extra||!id||!p?.models?.[id]?.capabilities?.input?.includes('image'))throw Error('Choose a configured vision model by provider/model ID')
  const base=p.settings?.baseURL
  if(!/^http:\/\/127\.0\.0\.1:[1-9]\d{0,4}\/v1\/?$/.test(base))throw Error('Only explicit loopback providers are eligible')
  return base
}
export async function identity(id){
  if(!/^ses_[A-Za-z0-9_-]+$/.test(id||''))throw Error('OpenCode session identity unavailable')
  const {DatabaseSync}=await import('node:sqlite')
  const db=new DatabaseSync(path.join(process.env.XDG_DATA_HOME||path.join(os.homedir(),'.local','share'),'opencode','opencode.db'),{readOnly:true})
  try{
    const row=db.prepare('SELECT directory,model,time_busy,time_idle FROM session_v2 WHERE id=?').get(id)
    const msg=db.prepare("SELECT json_extract(data,'$.model') AS model FROM session_message WHERE session_id=? AND type='assistant' ORDER BY seq DESC LIMIT 1").get(id)
    const key=v=>{const m=JSON.parse(v);return m.providerID+'/'+m.id}
    if(!row||!msg||!row.time_busy||row.time_idle>=row.time_busy||key(row.model)!==key(msg.model))throw Error('Cannot verify current model')
    return {root:canonical(row.directory),model:key(row.model)}
  } finally {db.close()}
}
export function selectImages(r,mode,seen){
  const failed=r.steps.filter(x=>x.pass===false).map(x=>x.image)
  const crops=r.steps.filter(x=>x.action==='capture'||x.action==='compare').map(x=>x.image)
  const files=r.completion?[...crops.reverse(),r.after,r.before]:mode==='full'?[r.before,...failed,r.after,...r.steps.map(x=>x.image)]:
    (crops.length?[...crops.slice(-2),...failed]:[...failed,r.after,r.before])
  const images=[]
  let bytes=0
  for(const name of new Set(files.filter(Boolean))){
    const data=downsize(fs.readFileSync(path.join(path.dirname(r.review),name)))
    const digest=createHash('sha256').update(data).digest('hex')
    if(seen.has(digest)||bytes+data.length>2500000)continue
    seen.add(digest);bytes+=data.length
    images.push({name,data})
    if(images.length>=(mode==='full'?4:2))break
  }
  return images
}
export async function delivery(r,project,id){
  const start=performance.now()
  const v=r.vision={mode:'standard',images:[],bytes:0}
  let content=[]
  try{
    const {vision,root}=target(project)
    if(!vision)return []
    const current=await identity(id)
    if(current.root!==root||current.model!==vision.model||endpoint(current.model)!==vision.baseURL||!['smart','full'].includes(vision.mode))throw Error('No matching folder and active model grant')
    v.mode=vision.mode;v.model=current.model
    const history=path.join(state,id+'-'+createHash('sha256').update(current.model).digest('hex').slice(0,12)+'.hashes.json')
    const seen=new Set(fs.existsSync(history)?JSON.parse(fs.readFileSync(history,'utf8')):[])
    const images=selectImages(r,v.mode,r.completion?new Set():seen)
    fs.writeFileSync(history,JSON.stringify([...seen].slice(-100)),{mode:0o600})
    for(const {name,data} of images){
      v.images.push(name);v.bytes+=data.length
      content.push({type:'image',mimeType:'image/png',data:data.toString('base64')})
    }
    if(!images.length)v.reason='No new eligible images within size limit'
  }catch(e){v.reason='Images withheld: '+e.message.slice(0,160);content=[]}
  finally{v.processingMs=Math.round(performance.now()-start)}
  return content
}
