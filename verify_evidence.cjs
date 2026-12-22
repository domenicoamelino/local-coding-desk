const {chromium}=require('playwright-core'),assert=require('assert/strict');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true})
 try{
 const p=await b.newPage({viewport:{width:1200,height:950}})
 p.setDefaultTimeout(5000);const errors=[];p.on('pageerror',e=>errors.push(e.message))
 await p.goto(process.argv[2])
 await p.click('#proof summary')
 for(const [id,value] of [['diffView','+Hello'],['faultView','nearest_source_only'],['testView','node --check label.js'],['accessView','node --check label.js']]){
 await p.click('#'+id);assert((await p.locator('#evidence').innerText()).includes(value),id)
 }
 await p.click('#lead');await p.locator('.row').filter({hasText:'label.js'}).first().click()
 assert((await p.locator('#detail').innerText()).includes('args'))
 await p.click('#dev');assert(await p.locator('.row').count())
 await p.setViewportSize({width:390,height:840})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 assert.deepEqual(errors,[]);console.log('Engineering evidence PASS')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
