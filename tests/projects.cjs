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
 let body
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 await p.route('**/*',r=>{
   const url=new URL(r.request().url()).pathname
   if(url==='/live/sample')return r.fulfill({json:{now:30,jobLimit:9000,developerLimit:7200,console:[],repeats:5}})
   if(url==='/settings')return r.fulfill({json:{value:{},history:[]}})
   if(url==='/pair-code')return r.fulfill({json:{code:'test-code'}})
   if(url==='/lifecycle'){
     body=r.request().postDataJSON()
     data.flows[0].lifecycle={state:'frozen',ops:['resume','original','latest','delete']}
     return r.fulfill({json:{}})
   }
   if(url==='/project'){
    const req=r.request().postDataJSON()
    if(req.op==='refresh')Object.assign(data.library.abc,{status:'uploaded',sid:'456'})
    return r.fulfill({json:{}})
   }
   if(url==='/owner'){body=r.request().postDataJSON();return r.fulfill({json:{}})}
   if(url==='/new'){body=r.request().postDataJSON();return r.fulfill({json:{id:'sample'}})}
   if(url==='/state')return r.fulfill({json:data})
   if(url==='/build'||url==='/owner'){body=r.request().postDataJSON();return r.fulfill({json:{}})}
   if(['/','/app.js','/projects.js','/app.css','/advice.js','/traffic.js','/preferences.js'].includes(url))return r.fulfill({path:path.join(__dirname,'../apps/server/web',url==='/'?'index.html':url)})
   return r.fulfill({json:{}})
 })
 await p.goto('https://fixture.ts.net:8447/')
 p.setDefaultTimeout(4000)
 await p.getByText('+ New change',{exact:true}).click()
 await p.locator('.blankChange').waitFor()
 assert.equal(await p.locator('#changeText').inputValue(),'')
 await p.locator('#tree .change button').first().click()
 await p.locator('#changeMode').selectOption({index:1})
 await p.locator('#changeText').fill('Fix labels')
 await p.locator('#sendChange').click()
 await p.locator('#sendChange').filter({hasText:'Preview request'}).waitFor()
 assert.equal(await p.locator('#changeText').inputValue(),'Fix labels')
 await p.locator('#sendChange').click()
 await p.waitForTimeout(300)
 assert.equal(body.parent,'sample')
 assert.equal(body.sid,'456')
 assert.equal(body.pid,'abc')
 await p.getByText('Project settings',{exact:true}).click()
 await p.locator('.projectDialog').waitFor()
 await p.keyboard.press('Escape')
 await p.getByText('+ New change',{exact:true}).click()
 await p.locator('#changeText').fill('A new feature')
 data.copies.approval='refresh'
 await p.evaluate(()=>refresh())
 assert.match(await p.locator('#approvalNotice').innerText(),/Refresh project snapshot/)
 assert.equal(await p.locator('#sendChange').isDisabled(),true)
 data.copies.approval=null
 await p.evaluate(()=>refresh())
 assert.equal(await p.locator('#changeText').inputValue(),'A new feature')
 assert.equal(await p.locator('#sendChange').isEnabled(),true)
 await p.locator('#sendChange').click()
 await p.waitForTimeout(300)
 assert.equal(body.parent,null)
 assert.equal(body.goal,'A new feature')
 data.flows[0].ownerChoice={can_change:true,job:'job',proof:'fixture',changed:[],diff:{created:[],modified:[],deleted:[]}}
 await p.evaluate(()=>refresh())
 await p.locator('#changeMode').selectOption({index:1})
 await p.locator('#changeText').fill('Correct the change')
 p.once('dialog',d=>d.accept())
 await p.getByText('Prepare correction →').click()
 await p.waitForTimeout(300)
 assert.equal(body.decision,'change')
 assert.equal(body.proof,'fixture')
 data.copies.entries=[{sid:'456',status:'working',step:null,mine:true}]
 Object.assign(data.flows[0],{sid:'456',phase:'plan',job:undefined,ownerChoice:null,preview:{text:'Test brief',effort:'medium'},events:[],runs:[]})
 await p.evaluate(()=>refresh())
 await p.getByText('Review what goes to OpenAI',{exact:true}).waitFor()
 const flow=data.flows[0]
 Object.assign(flow,{phase:'owner_approval',approved:true,job:'job',plan:{},runs:['job'],lifecycle:{proof:'stamp',state:'running',actor:'Developer',start:Date.now()/1000,ops:['stop']}})
 data.flows.push({...flow,id:'other',goal:'Other work',approved:false,lifecycle:{state:'waiting',ops:['stop']}})
 await p.evaluate(()=>{folds.set('abc',false);selectRun(current.flows[0],'abc')})
 await p.evaluate(()=>refresh())
 await p.locator('#tree .hotRun').waitFor()
 await p.evaluate(()=>selectRun(current.flows[1],'abc'))
 assert.equal(await p.locator('#tree .hotRun').isVisible(),true)
 p.once('dialog',d=>d.accept())
 await p.locator('#tree .stopChange').click()
 await p.locator('#tree span').filter({hasText:'Frozen'}).waitFor()
 assert.equal(body.id,'sample')
 assert.equal(body.proof,'stamp')
 await p.locator('#tree span').filter({hasText:'Frozen'}).click()
 await p.getByText('Restart · latest',{exact:true}).waitFor()
 assert.deepEqual(errors,[])
 console.log('Sidebar, refresh, draft, project settings, new and linked previews passed')
 }finally{await b.close()}
})()
