import {expand,readValue,stateCheck,regions,visual} from './functional.mjs'
import {inspect,InvalidTest,classify} from './observations.mjs'
import {delta} from './pixels.mjs'
import fs from 'node:fs'
import path from 'node:path'
import {randomUUID} from 'node:crypto'
import {chromium} from '@playwright/test'
import {schema} from './schema.mjs'
import {state,target,edge} from './paths.mjs'
import {report} from './review.mjs'

const assets=/\.(?:html?|m?js|css|png|jpe?g|gif|webp|svg|ico|woff2?|ttf|avif)$/i
function localFile(root,url){
  const name=decodeURIComponent(url.pathname)
  if(/[\\:\0]/.test(name)||name.split('/').some(s=>s.startsWith('.')||s==='node_modules'))return
  const file=path.resolve(root,'.'+name+(name.endsWith('/')?'index.html':''))
  const real=fs.realpathSync.native(file)
  if(path.relative(real,file)!==''||path.relative(root,real).startsWith('..')||!assets.test(real))return
  const stat=fs.statSync(real)
  if(stat.isFile()&&stat.size<=12*1024*1024)return real
}
import {styles,compareBaseline,revision,assess} from './baseline.mjs'
const sessions=new Map()
export async function run(input,control={}){
  const started=performance.now()
  const opts=schema.parse(control.contract?{...input,steps:[{action:'capture'}]}:input)
  if(control.contract)opts.steps=expand(input.steps)
  const grant=target(opts.project)
  const {root,url}=grant
  const keep=['start','continue'].includes(opts.session),resume=['continue','finish'].includes(opts.session)
  if(opts.final&&opts.session!=='fresh')throw new InvalidTest('Final review needs a fresh session with all steps in one call')
  if((keep||resume)&&!control.id)throw new InvalidTest('Session continuation requires OpenCode session identity')
  const key=control.id
  const binding=JSON.stringify([grant,opts.page,opts.width,control.model])
  const prior=sessions.get(key)
  if(resume&&(!prior||prior.binding!==binding))throw new InvalidTest('No matching live page. Start again with session start and matching folder, model, width and path.')
  if(opts.final&&!grant.baseline)throw new InvalidTest('Owner must first capture a baseline in the launcher')
  if(opts.final&&!grant.vision)throw new InvalidTest('No vision grant. Ask owner, never change permissions yourself.')
  const origin=url||'https://desk.invalid'
  const start=new URL(opts.page,origin)
  if(start.origin!==origin||start.username||start.password)throw Error('Use an authorized relative page path')
  const dir=path.join(state,'runs',new Date().toISOString().replaceAll(':','-')+'-'+randomUUID().slice(0,8))
  fs.mkdirSync(dir,{recursive:true})
  const result={fresh:!resume,session:opts.session,dialogs:[],page:opts.page,issues:[],console:[],goal:opts.goal,status:'unverified',steps:[],errors:[],blocked:[],review:path.join(dir,'review.html')}
  let browser,timeout,ctx,page
  const live=resume?prior:{}
  if(prior){
    sessions.delete(key);clearTimeout(prior.timer)
    if(!resume)await prior.browser.close().catch(()=>{})
  }
  live.result=result
  try{
  if(resume){
    if(live.interrupted)throw new InvalidTest('Page changed or was blocked between calls. Start a fresh session.')
    ;({browser,ctx,page}=live)
  }else{
  browser=await chromium.launch({channel:edge?'msedge':undefined,chromiumSandbox:!(process.platform==='linux' && process.env.LCD_BROWSER_ISOLATION==='offline-container' && process.getuid()!==0 && fs.existsSync('/.dockerenv')),headless:true,
    args:['--disable-background-networking','--disable-extensions','--disable-sync','--disable-quic','--force-webrtc-ip-handling-policy=disable_non_proxied_udp','--host-resolver-rules=MAP * ~NOTFOUND']})
  timeout=setTimeout(()=>browser.close().catch(()=>{}),control.contract?160000:65000)
    ctx=await browser.newContext({serviceWorkers:'block',acceptDownloads:false,viewport:{width:opts.width,height:800},permissions:[]})
    ctx.setDefaultTimeout(3500)
    const blocked=value=>{live.interrupted=true;if(live.result.blocked.length<10)live.result.blocked.push(value)}
    await ctx.routeWebSocket('**/*',ws=>{blocked('WebSocket');ws.close()})
    await ctx.route('**/*',async route=>{
      try{
        const r=route.request(),u=new URL(r.url())
        if(u.origin!==origin||u.username||u.password||r.method()!=='GET'){
          blocked(r.method()+' '+u.origin);return await route.abort()
        }
        if(url){
          const res=await route.fetch({maxRedirects:0,timeout:5000})
          if(res.status()>=300&&res.status()<400){blocked('Redirect');return await route.abort()}
          return await route.fulfill({response:res})
        }
        const file=localFile(root,u)
        if(file)return await route.fulfill({path:file})
      }catch{}
      await route.fulfill({status:404,body:'Unavailable'}).catch(()=>{})
    })
    page=await ctx.newPage()
    ctx.on('page',p=>{blocked('Popup');p.close().catch(()=>{})})
    const error=v=>{live.interrupted=true;if(live.result.errors.length<10)live.result.errors.push(String(v).slice(0,300))}
    page.on('pageerror',e=>{live.result.issues.push('page-error');error(e)})
    page.on('console',m=>{if(live.result.console.length<12)live.result.console.push(m.type()+': '+m.text().slice(0,200))})
    page.on('console',m=>{if(m.type()==='error'){live.result.issues.push('console-error');error(m.text())}})
    page.on('response',r=>{if(r.status()>=400){live.result.issues.push('resource-error');error(r.status()+' '+new URL(r.url()).pathname)}})
    page.on('dialog',async d=>{
      const expected=live.dialog
      live.dialog=null
      const valid=expected&&expected.type===d.type()&&(expected.message===undefined||expected.message===d.message())
      live.result.dialogs.push({type:d.type(),message:d.message().slice(0,200),answer:valid?expected.answer:'dismiss'})
      if(!valid){live.result.issues.push('unexpected-dialog');error('Unexpected dialog. Declare dialog on the triggering action.')}
      await (valid&&expected.answer==='accept'?d.accept(expected.text):d.dismiss()).catch(error)
    })
    Object.assign(live,{page,ctx,browser,binding})
  }
  if(resume)timeout=setTimeout(()=>browser.close().catch(()=>{}),65000)
    const captures=new Map()
    const snap=async (label,selector)=>{
      let clip
      if(selector){
        const loc=page.locator(selector)
        await loc.waitFor({state:'visible'})
        const box=await loc.boundingBox()
        if(!box)throw new InvalidTest('No visible region to capture')
        const x=Math.max(0,Math.floor(box.x)),y=Math.max(0,Math.floor(box.y))
        const width=Math.min(opts.width,Math.ceil(box.x+box.width))-x
        const height=Math.min(800,Math.ceil(box.y+box.height))-y
        if(width<=0||height<=0)throw new InvalidTest('Region is outside the viewport. Capture a visible selector.')
        clip={x,y,width,height}
      }
      const file=label+'.png'
      await page.screenshot({clip,path:path.join(dir,file),animations:'disabled',timeout:4500})
      return file
    }
    if(!resume)await page.goto(start.href,{waitUntil:'load',timeout:10000})
    result.before=await snap('before')
    if(control.discover)result.discovery=await page.evaluate(()=>({
      controls:[...document.querySelectorAll('button,input,select,textarea,form,dialog,[role=button],[draggable=true]')].slice(0,40).map(x=>[x.tagName,x.id.slice(0,48),(x.getAttribute('aria-label')||x.innerText||x.type||'').trim().slice(0,38)]),
      storageKeys:Object.keys(localStorage).slice(0,12).map(k=>k.slice(0,60))
    }))
    if(control.record&&control.visual)result.regions=await regions(page,control.visual)
    const selectors=control.record||grant.baseline?.selectors
    if(selectors&&!resume&&(control.record||opts.final||opts.page===grant.baseline.page&&opts.width===grant.baseline.width)){
      result.initial=await styles(page,selectors)
      if(!control.record){
        compareBaseline(result,grant.baseline,dir,opts)
        if(grant.baseline.visual)visual(dir,result,grant.baseline.regions,await regions(page,grant.baseline.visual))
        result.current=revision(root)
      }
    }
    captures.set('',result.before)
    let checks=0;const stacks=new Map()
    for(const s of opts.steps){
      const tick=performance.now()
      const row={requirement:s.requirement,action:s.action,selector:s.selector,property:s.property,label:s.label||[s.action,s.selector,s.property].filter(Boolean).join(' '),expected:s.expected}
      row.step=result.steps.length+1;row.iteration=s.iteration;result.steps.push(row)
      try{
        const l=page.locator(s.selector||'body')
        live.dialog=s.dialog
        switch(s.action){
          case 'contract':throw new InvalidTest('No contract loaded')
          case 'backdrop':{
            const point=await l.evaluate(el=>{
              const r=el.getBoundingClientRect()
              for(const x of [3,r.width-3])for(const y of [3,r.height-3])
                if(document.elementFromPoint(r.left+x,r.top+y)===el)return {x,y}
            })
            if(!point)throw new InvalidTest('No exposed backdrop corner. Check visibility and selector.')
            await l.click({position:point});break
          }
          case 'restore':{
            if(!result.baseline)throw new InvalidTest('Restore checks need a fresh matched baseline')
            row.image=await snap('step-'+result.steps.length)
            row.diff=delta(dir,'original.png',row.image,'restore-'+result.steps.length,0)
            row.actual=JSON.stringify(await styles(page,selectors))
            row.expected=JSON.stringify(grant.baseline.styles)
            row.pass=row.actual===row.expected&&row.diff.percent<=grant.baseline.maxChangedPercent
            checks++;break
          }
          case 'drag':{
            const {dx=0,dy=0}=s
            if(!s.selector||(!dx&&!dy))throw new InvalidTest('Drag needs a selector and a nonzero dx or dy')
            await l.hover()
            const box=await l.boundingBox()
            if(!box)throw new InvalidTest('Drag target is hidden')
            const x=box.x+box.width/2,y=box.y+box.height/2
            if(x+dx<0||x+dx>=opts.width||y+dy<0||y+dy>=800)throw new InvalidTest('Drag endpoint outside viewport')
            await page.mouse.move(x,y)
            await page.mouse.down()
            try{await page.mouse.move(x+dx,y+dy,{steps:12})}finally{await page.mouse.up()}
            row.actual=JSON.stringify({dx,dy})
            break
          }
          case 'double':await l.dblclick();break
          case 'wait':await l.waitFor({state:'visible'});break
          case 'captureState':case 'compareState':
            await stateCheck(page,s,stacks,row)
            if(s.action==='compareState'){checks++;if(!row.pass&&!result.steps.some(x=>x.image))row.image=await snap('failure')}
            break
          case 'click':await l.click();break
          case 'fill':await l.fill(s.value);break
          case 'select':await l.selectOption(s.value);break
          case 'press':await l.press(s.value);break
          case 'reload':await page.reload({waitUntil:'load'});break
          case 'console':row.actual=result.console.join('\n');break
          case 'capture':
            row.image=await snap('step-'+result.steps.length,s.selector)
            captures.set(s.selector||'',row.image)
            break
          case 'compare':{
            const base=captures.get(s.selector||'')
            if(!base)throw new InvalidTest('Capture the same selector before interacting, then compare it.')
            if(!['changed','unchanged'].includes(s.expected))throw new InvalidTest('Compare expects changed or unchanged.')
            row.image=await snap('step-'+result.steps.length,s.selector)
            row.diff=delta(dir,base,row.image,'diff-'+result.steps.length,s.tolerance)
            row.threshold=s.threshold??0.1
            row.actual=row.diff.percent>row.threshold?'changed':'unchanged'
            row.pass=row.expected===row.actual
            checks++
            break
          }
          case 'inspect':row.actual=await inspect(page,s);break
          case 'check':{
            
            const deadline=Date.now()+2000
            do{
              row.actual=await readValue(page,s)
              if(row.actual===s.expected)break
              await page.waitForTimeout(100)
            }while(Date.now()<deadline)
            checks++
            row.pass=row.actual===s.expected
            if(s.property==='storage')row.actual='[local only]'
            if(!control.contract||result.steps.filter(x=>x.image).length<8)row.image=await snap('step-'+result.steps.length)
            break
          }
        }
        if(live.dialog)throw new InvalidTest('Expected native dialog did not appear on this action')
        if(row.pass===false){
          row.category='assertion-mismatch'
          result.issues.push(row.category)
        }
      }catch(e){
        row.pass=false;row.category=classify(e);row.actual=e.message.slice(0,400)
        result.issues.push(row.category);live.interrupted=true;result.errors.push(row.actual);break
      }finally{live.dialog=null;row.ms=Math.round(performance.now()-tick)}
    }
    result.after=await snap('after')
    result.diff=delta(dir,result.before,result.after,'difference',10)
    if(result.blocked.length)result.issues.push('policy-block')
    result.status=result.errors.length||result.blocked.length||result.steps.some(x=>x.pass===false)?'failed':checks?'passed':'unverified'
    if(keep&&!live.interrupted&&!result.issues.length){
      if(sessions.size>=3)throw new InvalidTest('Finish an active browser session first')
      live.timer=setTimeout(()=>{sessions.delete(key);live.browser.close().catch(()=>{})},300000)
      live.timer.unref()
      sessions.set(key,live)
      result.continuation='Same live page available for 5 minutes. Use session continue or finish.'
    }else await ctx.close()
  }catch(e){result.issues.push(classify(e));result.status='failed';result.errors.push(e.message.slice(0,300))}
  finally{clearTimeout(timeout);if(!keep||sessions.get(key)!==live)await (browser||live.browser)?.close().catch(()=>{})}
  result.issues=[...new Set(result.issues)]
  if(result.issues.length||result.errors.length||result.blocked.length)result.status='failed'
  result.durationMs=Math.round(performance.now()-started)
  if(result.status!=='passed')result.guidance=result.issues.includes('invalid-test')?'Repair the test input first.':result.blocked.length?'Review blocked requests with the owner. Do not bypass restrictions.':result.issues.includes('infrastructure')?'Check the browser installation and test server.':result.issues.includes('page-error')?'Check the error on the actual application page before editing. A partial fixture may lack required elements.':result.issues.includes('selector-or-visibility')?'Check selector, visibility and page state first.':'Inspect actual vs expected. Use exact values, not descriptions. Test the original page.'
  if(opts.final)assess(result)
  persist(result)
  return result
}
export function persist(result){
  const dir=path.dirname(result.review)
  fs.writeFileSync(path.join(dir,'result.json'),JSON.stringify(result,null,2))
  fs.writeFileSync(result.review,report(result))
}
