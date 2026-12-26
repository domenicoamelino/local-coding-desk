// Independent, offline drag replay. Only numeric geometry leaves the browser.
const {chromium}=require('/opt/kit/node_modules/playwright')
const fs=require('node:fs')
const {handle,column,dx,original}=JSON.parse(process.argv[1])
;(async()=>{
 const b=await chromium.launch({chromiumSandbox:true,args:['--disable-gpu']})
 try {
  const page=await b.newPage({viewport:{width:1280,height:800},serviceWorkers:'block'})
  await page.route('**/*',r=>r.request().url().startsWith('file:///project/')?r.continue():r.abort())
  page.setDefaultTimeout(4000)
  await page.goto('file:///project/index.html')
  await page.evaluate(()=>document.fonts.ready)
  const out={originalMatches:await page.locator(original).count(),samples:[]}
  for(const [delta,name] of [[0,'before'],[dx,'expanded'],[-dx,'restored']]){
   if(delta){
    const l=page.locator(handle)
    await l.hover()
    const {x,y,width,height}=await l.boundingBox()
    const start=x+width-2
    await page.mouse.move(start,y+height/2)
    await page.mouse.down()
    try{await page.mouse.move(start+delta,y+height/2,{steps:12})}finally{await page.mouse.up()}
   }
   await page.mouse.move(1,1)
   await page.waitForTimeout(300)
   out.samples.push(await page.locator(column).evaluate(el=>{
    const rect=el.getBoundingClientRect()
    const rows=[...document.querySelectorAll('.chartrow .taskname')].filter(n=>n.getClientRects().length)
    const labels=rows.map(n=>n.querySelector('.name')).filter(Boolean)
    const aligned=rows.length>0&&rows.every(n=>Math.abs(n.getBoundingClientRect().right-rect.right)<1)
    // Probe a long name on a temporary clone in the same flex layout.
    const widths=labels.map(n=>{
     const clone=n.cloneNode(false)
     clone.textContent='W'.repeat(160)
     n.replaceWith(clone)
     try{return clone.clientWidth}finally{clone.replaceWith(n)}
    })
    return {width:Math.round(rect.width),rows:rows.length,aligned,label:widths.length?Math.max(...widths):null}
   }))
   await page.screenshot({path:'/out/'+name+'.png',animations:'disabled'})
  }
  console.log(JSON.stringify(out))
 }finally{await b.close()}
})().catch(()=>{console.error('Offline resize measurement unavailable');process.exitCode=1})
