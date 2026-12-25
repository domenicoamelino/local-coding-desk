import {createInterface} from 'node:readline/promises'
import {spawnSync} from 'node:child_process'
import {canonical,kit} from './paths.mjs'
import path from 'node:path'
// Fail before changing grants when a checkout is incomplete.
await Promise.all([import('./run.mjs'),import('./vision.mjs')])
const rl=createInterface({input:process.stdin,output:process.stdout})
try{
  const pathInput=process.argv[2]||await rl.question('Trusted project folder (paste or drag here): ')
  if(!pathInput.trim())throw Error('No folder selected')
  const root=canonical(path.resolve(pathInput.trim().replace(/^"|"$/g,'')))
  const endpoint=(await rl.question('Static site: press Enter. Running dev app: http://127.0.0.1:PORT  ')).trim()
  console.log('Allow browser checks for',root,endpoint||'(static assets only)')
  console.log('This persists across sessions. Use trusted code and synthetic data. Forget with desk-browser.cmd forget.')
  const ok=await rl.question('Type YES to authorize and open OpenCode: ')
  if(ok==='YES'){
    const model=(await rl.question('Standard (Enter), or exact local vision ID e.g. minisforum/qwen36-opencode:128k: ')).trim()
    let mode='smart'
    if(model){
      mode=(await rl.question('Image mode smart (Enter) or full: ')).trim()||'smart'
      console.log('Screenshots may enter session history. Only use synthetic data. Never switch providers or share this session.')
      if((await rl.question('Type IMAGES to allow '+model+' for this folder: '))!=='IMAGES')throw Error('Vision authorization canceled')
    }
    const requirements=(await rl.question('Acceptance checks separated by | (Enter for exploratory checks only): ')).split('|').map(x=>x.trim()).filter(Boolean)
    const selectors=(await rl.question('One visible main surface CSS selector or Enter for body only: ')).trim()
    const page=(await rl.question('Page path (Enter for /): ')).trim()||'/'
    const maxChangedPercent=Number((await rl.question('Allowed initial pixel change % for intentional layout edits (Enter for zero): ')).trim())
    rl.close()
    const invoke=(exe,args)=>{
      const r=spawnSync(exe,args,{stdio:'inherit',cwd:root})
      if(r.error)throw r.error
      if(r.status!==0)throw Error('Command failed: '+exe)
    }
    invoke(process.execPath,[path.join(kit,'setup.mjs'),'allow',root,...(endpoint?[endpoint]:[])])
    invoke(process.execPath,[path.join(kit,'setup.mjs'),'vision',root,model||'off',mode])
    if(requirements.length){
      const {baseline}=await import('./baseline.mjs')
      const captured=await baseline(root,{page,maxChangedPercent,requirements,selectors:selectors?[selectors]:[]})
      console.log(captured)
      if(!captured.source.head)console.warn('No Git revision available. This reference is a working-page snapshot only.')
      if(captured.source.dirty)console.warn('Baseline includes uncommitted changes. Do not treat it as Git HEAD.')
    }else console.log('Exploratory session. No new baseline captured.')
    if(model)console.log('Start a fresh session and select '+model+' with /models.')
    invoke('opencode',[])
  }
}finally{rl.close()}
