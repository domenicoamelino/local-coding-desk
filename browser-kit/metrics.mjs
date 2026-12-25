import os from 'node:os'
import path from 'node:path'
import {DatabaseSync} from 'node:sqlite'

const db=new DatabaseSync(path.join(process.env.XDG_DATA_HOME||path.join(os.homedir(),'.local','share'),'opencode','opencode.db'),{readOnly:true})
try{
  const id=process.argv[2]
  if(!id){
    console.table(db.prepare('SELECT id,title FROM session_v2 ORDER BY time_updated DESC LIMIT 10').all())
  }else{
    const session=db.prepare('SELECT id,time_created,time_busy,time_idle,tokens_input,tokens_cache_read,tokens_output,tokens_reasoning FROM session_v2 WHERE id=?').get(id)
    if(!session)throw Error('Unknown session')
    const rows=db.prepare("SELECT time_updated,data FROM session_part WHERE session_id=? AND type='tool' ORDER BY time_updated").all(id)
    const seconds=t=>t==null?null:Math.round((t-session.time_created)/100)/10
    const calls=rows.map(({time_updated,data})=>({at:seconds(time_updated),...JSON.parse(data)}))
    const edits=calls.filter(x=>['write','edit','apply_patch'].includes(x.name))
    const browser=calls.filter(x=>x.name==='desk_playwright_validate').map(x=>{
      let r
      try{r=JSON.parse(x.state.error?.message||x.state.content?.[0]?.text)}catch{}
      return {atSeconds:x.at,status:r?.status??x.state.status,issues:r?.issues,browserMs:r?.durationMs,imageMs:r?.vision?.processingMs,images:r?.vision?.images?.length,bytes:r?.vision?.bytes}
    })
    console.log(JSON.stringify({id,elapsedWallSeconds:seconds(session.time_idle>=session.time_busy?session.time_idle:Date.now()),
      toolCalls:calls.length,firstEditSeconds:edits.find(x=>x.state.status==='completed')?.at??null,
      failedEdits:edits.filter(x=>x.state.status==='error').length,
      tokens:{input:session.tokens_input,cached:session.tokens_cache_read,output:session.tokens_output,reasoning:session.tokens_reasoning},
      firstDirectBrowserCallSeconds:browser[0]?.atSeconds??null,browser},null,2))
  }
}finally{db.close()}
