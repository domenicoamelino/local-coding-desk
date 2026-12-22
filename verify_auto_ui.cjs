const {chromium}=require('playwright-core'),assert=require('assert/strict');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true})
 try{
 const p=await b.newPage({viewport:{width:1150,height:840}})
 p.setDefaultTimeout(5000)
 await p.goto(process.argv[2])
 await p.click('#proof summary')
 await p.click('#accessView')
 const session=await p.locator('#session').innerText()
 console.log(session);assert(session.includes('Autonomous') && session.includes('2 approved'))
 assert((await p.locator('#evidence').innerText()).includes('node tools/check.mjs'))
 await p.click('#testView')
 const commands=await p.locator('#evidence').innerText()
 assert(commands.includes('Tech Lead')&&commands.includes('Developer')&&commands.includes('node --check label.js'))
 await p.setViewportSize({width:390,height:840})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 console.log('Autonomous dashboard PASS')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
