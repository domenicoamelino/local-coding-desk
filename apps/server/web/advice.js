function expertUsage(f){
 const calls=[...(f.messages||[]),...(f.earlierAdvice||[]),...(f.diagnostic?.history||[])]
 const extra=f.recovery||f.repair
 if(extra?.usage&&(!f.unimported||f.recovery||f.repair?.corrected))calls.push(extra)
 if(f.unimported)calls.push(f.unimported)
 const sum=k=>calls.reduce((n,m)=>n+(m.usage?.[k]||0),0)
 const input=sum('input_tokens'),output=sum('output_tokens')
 const total=calls.reduce((n,m)=>n+(m.usage?.total_tokens||((m.usage?.input_tokens||0)+(m.usage?.output_tokens||0))),0)
 return {input,output,total,seconds:calls.reduce((n,m)=>n+(m.seconds||0),0),calls:calls.length,
   missing:calls.some(m=>!m.usage?.total_tokens&&(m.usage?.input_tokens==null||m.usage?.output_tokens==null))}
}

function diagnosticDialog(f,d){
 const dlg=el('dialog',null,document.body,'projectDialog expertDialog')
 dlg.onclose=()=>dlg.remove()
 const final=d.mode==='timeout'
 el('h2',final?'Final evidence review':'Expert intervention',dlg)
 el('p','Only the text below can be sent. No automatic edits, Build approval or delivery.',dlg)
 const opt=el('details',null,dlg)
 el('summary','Optional excerpt · up to 500 characters',opt)
 const excerpt=el('textarea',null,opt)
 excerpt.maxLength=500;excerpt.placeholder='Optional sanitized detail. Never include secrets.'
 const cost=el('div',null,dlg)
 const preview=el('pre',null,dlg)
 const allow=check(dlg,'Share this exact text with ChatGPT using subscription usage')
 const status=el('p','Preparing locally…',dlg)
 const base={id:f.id,job:f.job,kind:d.mode}
 let packet
 const prepare=async()=>{
   send.disabled=true;allow.checked=false;update.disabled=true
   try{
     packet=await api('/diagnostic',{...base,op:'preview',excerpt:excerpt.value})
     preview.textContent=packet.text
     status.textContent=packet.model+' · '+packet.effort+' · expires '+new Date(packet.expires*1000).toLocaleTimeString()
     cost.replaceChildren();showEstimate(cost,packet.estimate)
     send.disabled=!!packet.estimate?.over
   }catch(e){status.textContent=e.message}
   finally{update.disabled=false}
 }
 excerpt.oninput=()=>{allow.checked=false;send.disabled=true}
 const update=el('button','Update preview',opt,'secondary')
 update.onclick=prepare
 const send=el('button','Send to Expert',dlg)
 send.onclick=async()=>{
   if(!allow.checked){status.textContent='Confirm sharing first.';return}
   send.disabled=true
   const digest=packet.digest
   dlg.close()
   try{await api('/diagnostic',{...base,op:'send',digest,consent:true})}
   catch(e){$('error').textContent=e.message}
   if(current){prior='';await refresh()}
 }
 el('button','Cancel',dlg,'secondary').onclick=()=>dlg.close()
 dlg.showModal()
 prepare()
}

function advicePanel(s,f){
 const d=f.diagnostic
 if(!d&&!f.earlierAdvice?.length)return
 if(!d?.mode&&!d?.history?.length&&!f.earlierAdvice?.length)return
 const box=el('section',null,s,'adviceBox')
 const final=d?.mode==='timeout'
 const live=d?.mode==='intervention'
 const metrics=d?.metrics
 const signal=metrics?.signal
 const due=live&&d.due&&!d.used
 box.classList.toggle('attention',!!(due||signal&&!d.used))
 el('h3',final?'Final Expert assessment':due?d.minutes+'-minute checkpoint · Expert review due':live?'Developer · Expert assistance':'Expert history',box)
 if(final)el('p','Verification needs owner attention. An assessment cannot certify, accept, restart or synchronize this work.',box)
 if(live&&!d.used)el('p',due?'Review the findings now. The Developer clock continues.':'The Developer keeps working. Reviews are due at 30, 60 and 90 minutes. Sending evidence requires approval.',box)
 if(signal)el('p',signal,box)
 if(metrics){
   const values=Object.entries(metrics.width_counts).map(([v,n])=>v+' × '+n).join(', ')
   el('p','Recent browser calls '+metrics.browser_calls+' · Failed '+metrics.failed+(values?' · Widths '+values:'')+
     (metrics.drags?' · Changed width checks after drag in same call '+metrics.changed_width_checks_after_drag_in_same_call:''),box)
 }
 if(d?.mode&&!d.used){
   const btn=el('button',final?'Preview final Expert review':'Preview Expert intervention',box,'secondary')
   btn.onclick=()=>diagnosticDialog(f,d)
 }
 const history=[...(f.earlierAdvice||[]),...(d?.history||[])]
 for(const m of history){
   el('small',new Date(m.time*1000).toLocaleTimeString()+' · '+(m.job||f.job)+' · '+m.kind+' · '+m.decision+' · '+m.seconds+' s',box)
   el('p',m.message,box)
   if(!m.job&&live&&m.kind===d.mode&&m.slot===d.slot&&m.decision==='revise'&&!d.delivery){
     button(box,'Send guidance to '+f.developer,async()=>{
       if(confirm('Attach the displayed advice once to the next local request within this approved Build?'))
         await api('/diagnostic',{op:'queue',id:f.id,job:f.job,kind:d.mode,proof:m.digest,confirm:true})
     })
   }
 }
 if(d?.delivery)el('p',d.delivery,box)
 if(d?.used&&!d.history.some(m=>m.kind===d.mode&&m.slot===d.slot))el('p','Expert submission recorded · awaiting response. No duplicate call will be sent.',box)
}
