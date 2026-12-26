import http from 'node:http'
import fs from 'node:fs'
import {spawn} from 'node:child_process'
import {randomBytes} from 'node:crypto'
import {setTimeout as delay} from 'node:timers/promises'

const config=JSON.parse(fs.readFileSync(process.env.OPENCODE_CONFIG))
const prompt=fs.readFileSync('/request/text','utf8')
const relay=http.createServer((req,res)=>{
 if(req.method!=='POST'||req.url!=='/v1/chat/completions'){res.writeHead(403).end();return}
 const chunks=[]
 let size=0
 req.on('data',c=>{size+=c.length;if(size<=16000000)chunks.push(c)})
 req.on('end',()=>{
  if(size>16000000){res.writeHead(413).end();return}
  const out=http.request({socketPath:'/inference/model.sock',path:req.url,method:'POST',
    headers:{'content-type':'application/json','content-length':size}},r=>{
   res.writeHead(r.statusCode,{'content-type':r.headers['content-type']||'application/json'})
   r.pipe(res)
  })
  out.on('error',()=>res.writeHead(503).end('Inference unavailable'))
  out.end(Buffer.concat(chunks))
 })
})
await new Promise(resolve=>relay.listen(18431,'127.0.0.1',resolve))
const env={...process.env,OPENCODE_SERVER_USERNAME:'opencode',OPENCODE_SERVER_PASSWORD:randomBytes(32).toString('hex')}
const server=spawn('opencode',['serve','--hostname','127.0.0.1','--port','0'],{env,stdio:['ignore','pipe','inherit']})
try{
 const address=await new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>reject(Error('OpenCode startup timeout')),35000)
  server.once('exit',()=>{clearTimeout(timer);reject(Error('OpenCode stopped'))})
  server.stdout.on('data',d=>{
   const url=d.toString().match(/http:\/\/127\.0\.0\.1:\d+/)?.[0]
   if(url){clearTimeout(timer);resolve(url)}
  })
 })
 const api=address+'/api/mcp'
 if((await fetch(api)).status!==401)throw Error('Missing local server authentication')
 const headers={Authorization:'Basic '+Buffer.from('opencode:'+env.OPENCODE_SERVER_PASSWORD).toString('base64')}
 for(let n=0;;n++){
  const {data}=await (await fetch(api,{headers})).json()
  if(data.some(x=>x.name==='desk_playwright'&&x.status.status==='connected'))break
  if(n>=120||data.some(x=>x.status.status==='failed'))throw Error('MCP unavailable '+JSON.stringify(data).slice(0,400))
  await delay(400)
 }
 console.log('Authenticated OpenCode ready. Browser connected.')
 const cli=spawn('opencode',['run','--server',address,'--agent','build','--format','json','--model',config.model,
   '--title','Local Coding Desk development',prompt],{env,stdio:['ignore','inherit','inherit']})
 process.exitCode=(await new Promise(resolve=>cli.on('close',resolve)))??1
}finally{server.kill();relay.closeAllConnections();relay.close()}
