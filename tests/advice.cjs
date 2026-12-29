const {chromium}=require('../browser-kit/node_modules/playwright')
const assert=require('node:assert/strict')
const path=require('node:path')
;(async()=>{
 const b=await chromium.launch({channel:'msedge',chromiumSandbox:true})
 try{
 const p=await b.newPage()
 const data={account:{status:'connected'},models:['Expert'],projects:{demo:{goal:'Example',files:['app.js']}},copies:{online:true,entries:[]},flows:[{id:'sample',project:'demo',sid:null,trusted:true,phase:'owner_approval',plan:{},expires:Date.now()/1000+120,job:'job',revision:'123',runs:['job'],messages:[],created:1}]}
 data.library={abc:{name:'demo',sid:'123',status:'synced',linked:true}}
 data.copies={registered:true,online:true,entries:[]}
 Object.assign(data.flows[0],{pid:'abc',goal:'Change column',id:'sample'})
 data.flows[0].events=[{stage:'start',time:10},{stage:'developer',time:20},...Array.from({length:61},(_,i)=>({stage:'inference',number:i+1,time:25}))]
 const f=data.flows[0]
 f.approved=true
 f.messages=[{result:{decision:'plan',message:'Check'},usage:{input_tokens:2292,output_tokens:214,reasoning_tokens:38},seconds:12}]
 f.diagnostic={mode:'intervention',minutes:30,due:true,metrics:{signal:'Repeated tests',width_counts:{'300px':47},browser_calls:99,failed:40,drags:8,changed_width_checks_after_drag_in_same_call:0},history:[]}
 let body
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 await p.route('**/*',r=>{
   const url=new URL(r.request().url()).pathname
   if(url==='/live/sample')return r.fulfill({json:{now:30,jobLimit:9000,developerLimit:7200,console:[],repeats:5}})
   if(url==='/settings')return r.fulfill({json:{value:{},history:[]}})
   if(url==='/pair-code')return r.fulfill({json:{code:'test-code'}})
   if(url==='/project'){
    const req=r.request().postDataJSON()
    if(req.op==='refresh')Object.assign(data.library.abc,{status:'uploaded',sid:'456'})
    return r.fulfill({json:{}})
   }
   if(url==='/owner'){body=r.request().postDataJSON();return r.fulfill({json:{}})}
   if(url==='/new'){body=r.request().postDataJSON();return r.fulfill({json:{id:'sample'}})}
   if(url==='/diagnostic'){
     body=r.request().postDataJSON()
     if(body.op==='preview')return r.fulfill({json:{text:'Test diagnosis',digest:'digest',expires:Date.now()/1000+600}})
     if(body.op==='send'){
       assert.ok(body.consent&&body.digest==='digest')
       f.diagnostic.used=true
       f.diagnostic.history.push({kind:'intervention',decision:'revise',message:'Try real drag',digest:'digest',usage:{input_tokens:50,output_tokens:10,total_tokens:60},seconds:4})
     }
     return r.fulfill({json:{}})
   }
   if(url==='/state')return r.fulfill({json:data})
   if(url==='/build'||url==='/owner'){body=r.request().postDataJSON();return r.fulfill({json:{}})}
   if(['/','/app.js','/projects.js','/app.css','/advice.js','/traffic.js','/preferences.js'].includes(url))return r.fulfill({path:path.join(__dirname,'../apps/server/web',url==='/'?'index.html':url)})
   return r.fulfill({json:{}})
 })
 await p.goto('https://fixture.ts.net:8447/')
 p.setDefaultTimeout(4000)
 await p.getByText(/30-minute checkpoint/).waitFor()
 assert.match(await p.locator('.expertTokens').textContent(),/2.506 OpenAI tokens/)
 await p.locator('.deskCosts summary').click()
 await p.getByLabel('Cost period').selectOption('All history')
 await p.getByLabel('Assumed cached Developer input').selectOption('50%')
 assert.match(await p.locator('.deskCosts summary').textContent(),/All history/)
 await p.getByText('Preview Expert intervention').click()
 await p.getByText('Test diagnosis').waitFor()
 await p.locator('.expertDialog').getByText('Send to Expert').click()
 assert.equal(body.op,'preview')
 await p.locator('.expertDialog input').check()
 await p.locator('.expertDialog').getByText('Send to Expert').click()
 await p.getByText('Try real drag').waitFor()
 assert.match(await p.locator('.expertTokens').textContent(),/2.566 OpenAI tokens/)
 p.once('dialog',d=>d.accept())
 await p.getByText(/Send guidance to/).click()
 await p.waitForTimeout(200)
 assert.equal(body.op,'queue')
 Object.assign(f,{phase:'accepted_unverified',report:{status:'blocked'}})
 Object.assign(f.diagnostic,{mode:'timeout',used:false})
 await p.evaluate(()=>refresh())
 await p.getByText('Preview final Expert review').waitFor()
 assert.equal(await p.getByText(/Send guidance to/).count(),0)
 data.copies.version='6J.1 script'
 data.copies.entries=[{flow:f.id,sid:'123',mine:true,label:'fixture',transfer:{proof:'abc',state:'conflict',issue:'Conflict in app.js',files:{modified:['app.js']}}}]
 await p.evaluate(()=>refresh())
 await p.locator('#error button').click()
 await p.getByText('Resolve conflict · merge').waitFor()
 await p.getByText('Terminate sync').waitFor()
 delete data.copies.entries[0].transfer
 await p.evaluate(()=>refresh())
 assert.equal(await p.locator('#error').textContent(),'')
 await p.locator('dialog.syncDialog').waitFor({state:'detached'})
 assert.deepEqual(errors,[])
 console.log('30-minute prompt, preview consent, handoff, final review and OpenAI token totals passed')
 }finally{await b.close()}
})()
