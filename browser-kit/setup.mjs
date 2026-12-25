import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import {spawnSync} from 'node:child_process'
import {state,registry,roots,kit,canonical,edge} from './paths.mjs'
import {endpoint,configPath} from './vision.mjs'
const [action='help',dir='.',url,mode='smart']=process.argv.slice(2)
fs.mkdirSync(state,{recursive:true,mode:0o700})
const name='desk_playwright'
if(action==='install'||action==='remove'){
  const loc=configPath()
  const ownedFile=path.join(state,'added-inputs.json')
  const owned=fs.existsSync(ownedFile)?JSON.parse(fs.readFileSync(ownedFile,'utf8')):{}
  const added=owned[loc]??=[]
  if(!fs.existsSync(loc)&&fs.existsSync(loc+'c')) throw Error('Existing JSONC detected. Use a strict JSON configuration first.')
  const source=fs.existsSync(loc)?fs.readFileSync(loc,'utf8'):'{}'
  const cfg=JSON.parse(source.replace(/^\uFEFF/,''))
  const rules=path.join(kit,'AGENTS.md'), entry=path.join(kit,'server.mjs')
  const old=cfg.mcp?.servers?.[name]
  if(old&&old.command?.[1]!==entry) throw Error('Another desk_playwright installation exists. Remove it first.')
  if(action==='install'){
    for(const id of ['qwen36-opencode:35b','qwen36-opencode:128k','qwen36-opencode:192k','qwen35-opencode:9b-128k','gemma4-opencode:26b','devstral-opencode:64k']){
      const input=cfg.providers?.minisforum?.models?.[id]?.capabilities?.input
      if(Array.isArray(input)&&!input.includes('image')){
        input.push('image')
        if(!added.includes(id))added.push(id)
      }
    }
    cfg.mcp??={}
    cfg.mcp.servers??={}
    cfg.mcp.servers[name]={type:'local',command:[process.execPath,entry],codemode:false,timeout:{execution:90000}}
    cfg.instructions??=[]
    if(!cfg.instructions.includes(rules))cfg.instructions.push(rules)
  }else{
    for(const id of added){
      const caps=cfg.providers?.minisforum?.models?.[id]?.capabilities
      if(Array.isArray(caps?.input))caps.input=caps.input.filter(x=>x!=='image')
    }
    delete owned[loc]
    if(old) delete cfg.mcp.servers[name]
    if(cfg.instructions)cfg.instructions=cfg.instructions.filter(x=>x!==rules)
  }
  if(JSON.stringify(cfg)!==JSON.stringify(JSON.parse(source.replace(/^\uFEFF/,'')))){
    fs.mkdirSync(path.dirname(loc),{recursive:true})
    if(fs.existsSync(loc))fs.copyFileSync(loc,loc+'.before-desk-'+Date.now()+'.bak',fs.constants.COPYFILE_EXCL)
    const tmp=loc+'.desk-'+process.pid
    fs.writeFileSync(tmp,JSON.stringify(cfg,null,2)+'\n',{flag:'wx',mode:0o600})
    fs.renameSync(tmp,loc)
  }
  fs.writeFileSync(ownedFile,JSON.stringify(owned),{mode:0o600})
  if(action==='remove'&&fs.existsSync(registry)){
    const list=roots()
    for(const project of list)delete project.vision
    fs.writeFileSync(registry,JSON.stringify(list,null,2),{mode:0o600})
  }
  console.log(action,loc,edge?'Edge':'Install Chromium with npx playwright install chromium if missing')
}else if(action==='vision'){
  const root=canonical(path.resolve(dir))
  const list=roots(),project=list.find(x=>x.root===root)
  if(!project)throw Error('Authorize this project for standard testing first')
  if(url==='off')delete project.vision
  else{
    if(!['smart','full'].includes(mode))throw Error('Choose smart or full')
    project.vision={model:url,baseURL:endpoint(url),mode}
  }
  fs.writeFileSync(registry,JSON.stringify(list,null,2),{mode:0o600})
  console.log(root,project.vision||'standard')
}else if(['allow','open','forget'].includes(action)){
  const root=canonical(path.resolve(dir))
  const list=roots().filter(x=>x.root!==root)
  if(url&&!/^http:\/\/127\.0\.0\.1:[1-9]\d{0,4}$/.test(url))throw Error('Use an exact http://127.0.0.1:PORT without a trailing slash')
  if(url)new URL(url)
  if(action!=='forget')list.push(roots().find(x=>x.root===root&&x.url===url)||{root,url})
  fs.writeFileSync(registry,JSON.stringify(list,null,2),{mode:0o600})
  console.log(action,root,url||'offline static')
  if(action==='open'){
    const result=spawnSync('opencode',[],{cwd:root,stdio:'inherit'})
    if(result.error)throw result.error
    process.exitCode=result.status??1
  }
}else if(action==='baseline'){
  const {baseline}=await import('./baseline.mjs')
  const spec=JSON.parse(fs.readFileSync(url,'utf8').replace(/^\uFEFF/,''))
  console.log(await baseline(dir,spec))
}else if(action==='list')console.log(roots())
else if(action==='check'){
  const {run}=await import('./run.mjs')
  const result=await run(JSON.parse(fs.readFileSync(dir,'utf8')))
  console.log(JSON.stringify(result,null,2))
  if(result.status!=='passed')process.exitCode=1
}else console.log('desk-browser allow|open|forget [folder] [http://127.0.0.1:PORT] | vision folder provider/model [smart|full] | vision folder off | list | check file.json')
