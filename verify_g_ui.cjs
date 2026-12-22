const {chromium}=require('playwright-core'),assert=require('assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true})
 try{
 const p=await browser.newPage({viewport:{width:1200,height:910}})
 p.setDefaultTimeout(7500)
 const errors=[];p.on('pageerror',e=>errors.push(e.message))
 p.on('dialog',d=>d.accept())
 await p.goto(process.argv[2])
 await p.waitForFunction(()=>document.querySelector('#requestState')?.textContent==='Needs input')
 await p.fill('#ownerNote','Hello is correct. Report.')
 await p.click('[data-flow=guide]')
 await p.waitForFunction(()=>document.querySelector('#requestFeedback').textContent.startsWith('Accepted'))
 await p.waitForFunction(()=>document.querySelector('#requestState').textContent==='Review required',null,{timeout:16000})
 await p.click('[data-flow=accept]')
 await p.waitForFunction(()=>document.querySelector('#requestState').textContent==='Complete')
 assert.deepEqual(errors,[])
 console.log('Edge guidance and confirmation PASS')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
