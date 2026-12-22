const {chromium}=require('playwright-core'),assert=require('assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true})
 try{
 const p=await browser.newPage({viewport:{width:1200,height:910}})
 p.setDefaultTimeout(7500)
 const errors=[];p.on('pageerror',e=>errors.push(e.message))
 p.on('dialog',d=>d.accept())
 await p.goto(process.argv[2])
 await p.waitForSelector('#steps button')
 await p.locator('#steps button').first().click()
 assert((await p.locator('#detail').innerText()).includes('Update'))
 await p.click('#dev');await p.locator('.row').first().click()
 assert((await p.locator('#detail').innerText()).includes('Developer'))
 await p.click('#lead');assert(await p.locator('.row').count())
 await p.click('#review');assert(await p.locator('.row').count())
 await p.click('#all');await p.fill('#query','sample');assert(await p.locator('.row').count())
 await p.click('#files');await p.waitForFunction(()=>document.querySelector('#paths').textContent.includes('sample.txt'));assert((await p.locator('#paths').innerText()).includes('sample.txt'))
 await p.setViewportSize({width:390,height:840})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 if(process.argv[2].startsWith('file'))assert(!(await p.locator('#commands').isVisible()))
 else{
 const resp=p.waitForResponse(r=>r.url().endsWith('/control'))
 await p.click('[data-act=return]')
 assert.equal((await resp).status(),204)
 }
 assert.deepEqual(errors,[]);console.log('Edge PASS')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
