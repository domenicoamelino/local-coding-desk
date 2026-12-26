const {chromium}=require('../browser-kit/node_modules/playwright')
const assert=require('node:assert/strict')
const path=require('node:path')
;(async()=>{
 const b=await chromium.launch({channel:'msedge',chromiumSandbox:true})
 try{
 const p=await b.newPage()
 const data={account:{status:'connected'},models:['Expert'],projects:{demo:{goal:'Example',files:['app.js']}},copies:{online:true,entries:[]},flows:[{id:'sample',project:'demo',sid:null,trusted:true,phase:'owner_approval',plan:{},expires:Date.now()/1000+120,job:'job',revision:'123',runs:['job'],messages:[],created:1}]}
 data.copies={registered:false,online:false,installer:true,entries:[]}
 data.flows[0].events=[{stage:'start',time:10},{stage:'developer',time:20},...Array.from({length:61},(_,i)=>({stage:'inference',number:i+1,time:25}))]
 let body
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 await p.route('**/*',r=>{
   const url=new URL(r.request().url()).pathname
   if(url==='/live/sample')return r.fulfill({json:{now:30,jobLimit:9000,developerLimit:7200,console:[],repeats:5}})
   if(url==='/settings')return r.fulfill({json:{value:{},history:[]}})
   if(url==='/pair-code')return r.fulfill({json:{code:'test-code'}})
   if(url==='/state')return r.fulfill({json:data})
   if(url==='/build'||url==='/owner'){body=r.request().postDataJSON();return r.fulfill({json:{}})}
   if(['/','/app.js','/projects.js','/app.css','/advice.js','/traffic.js','/preferences.js'].includes(url))return r.fulfill({path:path.join(__dirname,'../apps/server/web',url==='/'?'index.html':url)})
   return r.fulfill({json:{}})
 })
 await p.goto('https://fixture.ts.net:8447/')
 p.setDefaultTimeout(4000)
 await p.getByText('Generate pairing code').click()
 const key=p.getByLabel('Private pairing text')
 await p.waitForFunction(()=>document.querySelector('[aria-label="Private pairing text"]')?.value?.includes('test-code'))
 assert.equal(await key.inputValue(),'https://fixture.ts.net:8447 test-code')
 data.copies={...data.copies,registered:true,online:true,device:'Synthetic PC'}
 await p.locator('#companionStatus').filter({hasText:'Synthetic PC'}).waitFor()
 assert.equal(await key.count(),0)
 await p.locator('#workspace').click()
 await p.locator('.deskWarning').waitFor()
 assert.match(await p.locator('.deskBudget').textContent(),/Requests 61.*02:29:40.*01:59:50/)
 assert.deepEqual(errors,[])
 console.log('Onboarding, pairing, heartbeat, both clocks and warning passed')
 }finally{await b.close()}
})()
