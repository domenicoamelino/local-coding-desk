import {randomInt,randomUUID} from 'node:crypto'
import {PNG} from 'pngjs'
import {assess} from './baseline.mjs'
import {target} from './paths.mjs'
import {identity,endpoint} from './vision.mjs'

// Mark only the outgoing copy. Original pixels and local evidence remain untouched.
export function mark(data,code){
 const src=PNG.sync.read(data),width=Math.max(210,src.width)
 const out=new PNG({width,height:src.height+60})
 out.data.fill(255)
 PNG.bitblt(src,out,0,0,src.width,src.height,0,0)
 const segments=[[4,0,20,5],[24,4,5,20],[24,26,5,20],[4,45,20,5],[0,26,5,20],[0,4,5,20],[4,22,20,5]]
 for(const [i,d] of [...code].entries()){
  const mask=[63,6,91,79,102,109,125,7,127,111][+d]
  segments.forEach(([x,y,w,h],bit)=>{
   if(mask&(1<<bit))for(let j=y;j<y+h;j++)for(let k=x;k<x+w;k++){
    const p=4*((src.height+5+j)*width+10+39*i+k)
    out.data.fill(0,p,p+3)
   }
  })
 }
 return PNG.sync.write(out)
}
const pending=new Map()
export function issue(r,images,session,project){
 assess(r)
 if(!images.length||!session||r.completion.reasons.length!==1)return
 const code=String(randomInt(10000,100000)),ticket=randomUUID()
 const bytes=mark(Buffer.from(images[0].data,'base64'),code)
 const total=bytes.length+images.slice(1).reduce((n,x)=>n+Buffer.from(x.data,'base64').length,0)
 if(total>2500000)return
 images[0].data=bytes.toString('base64')
 r.vision.bytes=total
 r.ticket=ticket
 r.instruction='Read the five digits in the white footer of the first image. Use desk_playwright_observe with this ticket, code and specific visible observation.'
 for(const [key,item] of pending)if(item.until<Date.now()||item.session===session)pending.delete(key)
 if(pending.size>=32)pending.delete(pending.keys().next().value)
 pending.set(ticket,{r,code,session,project,until:Date.now()+600000})
}
export async function receive(args,session,identify=identity){
 const item=pending.get(args.ticket)
 if(!item||item.until<Date.now()||item.session!==session)throw Error('Missing, expired or wrong session ticket')
 pending.delete(args.ticket)
 const current=await identify(session),grant=target(item.project)
 if(current.root!==grant.root||current.model!==item.r.vision.model||grant.vision?.model!==current.model||
  grant.vision.baseURL!==endpoint(current.model)||grant.baseline?.run!==item.r.baseline.run)throw Error('Review authorization changed')
 if(args.code!==item.code)throw Error('Image code mismatch. Run final validation again.')
 const r=item.r
 r.receipt={model:current.model,observation:args.observation}
 delete r.ticket
 delete r.instruction
 assess(r)
 return r
}
