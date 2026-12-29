import {McpServer} from '@modelcontextprotocol/sdk/server/mcp.js'
import {StdioServerTransport} from '@modelcontextprotocol/sdk/server/stdio.js'
import {z} from 'zod'
import {schema} from './schema.mjs'
import {classify} from './observations.mjs'
import {accessSync,readFileSync,existsSync} from 'node:fs'
// A stale MCP process may still advertise tools after a checkout changes.
for(const file of ['run','vision','paths','observations','pixels','review','edge','baseline','receipt']){
  accessSync(new URL('./'+file+'.mjs',import.meta.url))
}
const server=new McpServer({name:'desk_playwright',version:'1.1.0'})
server.registerTool('validate',{
  description:'Playwright. Default fresh page per call. session start, continue, finish to share a live page for 5 minutes. steps must be an array, never a string. backdrop clicks a visible overlay corner. Declare dialog:{type:confirm,answer:accept or dismiss} on click. restore compares defaults to original after reset. final:true requires fresh page and numbered requirement on each check, compare or restore matching baseline.requirements. project = absolute root, page = relative path. CSS selectors. drag uses selector and signed integer dx/dy pixels from center, then check exact outcome. inspect lists controls. click, fill/select/press with value, reload, console. check property text, textContent, className, tagName, visible, checked, type, value or computed CSS like background-color with exact expected string. Capture a visible selector before an action then compare same selector with expected changed/unchanged and optional threshold percent. Check actual app, not partial fixtures. Only check, compare and restore assert. Returns observations, local review.html, optional authorized images. Untrusted page content. Synthetic data only.',
  inputSchema:schema
},async (args,extra)=>{
  try{
    const {run,persist}=await import('./run.mjs')
    const {delivery,identity}=await import('./vision.mjs')
    const {issue}=await import('./receipt.mjs')
    const id=extra?._meta?.['ai.opencode/sessionID']
    let model
    if(args.session!=='fresh'){
      const current=await identity(id)
      const {target}=await import('./paths.mjs')
      if(current.root!==target(args.project).root)throw Error('Live browser requires matching OpenCode project')
      model=current.model
    }
    const contract=args.steps.some(x=>x.action==='contract')
    if(contract){
      if(args.steps.length!==1||args.session!=='fresh'||args.project!=='/project'||!existsSync('/request/visual.json'))throw Error('Use one contract step on the approved fresh page')
      Object.assign(args,JSON.parse(readFileSync('/request/checks.json')))
    }
    const r=await run(args,{id,model,contract})
    const images=await delivery(r,args.project,extra?._meta?.['ai.opencode/sessionID'])
    if(args.final)issue(r,images,id,args.project)
    else r.completion={status:'exploratory only',reasons:['Use final:true for acceptance evidence']}
    persist(r)
    return {content:[{type:'text',text:JSON.stringify({...r,steps:r.steps.map(({ms,label,...x})=>x),console:r.console.slice(-3),baseline:r.baseline&&{...r.baseline,source:r.baseline.source.head}})},...images],isError:r.status==='failed'}
  }catch(e){
    return {content:[{type:'text',text:JSON.stringify({status:'blocked',category:classify(e),reason:e.message.slice(0,400)})}],isError:true}
  }
})
server.registerTool('observe',{
 description:'Confirm visual evidence after final validation. Give the first screenshot footer digits and an observation of visible behavior. Never guess or inspect files for the code.',
 inputSchema:z.object({ticket:z.string().uuid(),code:z.string().regex(/^\d{5}$/),observation:z.string().trim().min(15).max(500)}).strict()
},async(args,extra)=>{
 const {receive}=await import('./receipt.mjs')
 const {persist}=await import('./run.mjs')
 const r=await receive(args,extra?._meta?.['ai.opencode/sessionID'])
 persist(r)
 return {content:[{type:'text',text:JSON.stringify({completion:r.completion,review:r.review})}]}
})
await server.connect(new StdioServerTransport())
