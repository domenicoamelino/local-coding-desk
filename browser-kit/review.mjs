const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const shot=(src,title)=>src?`<figure><figcaption>${title}</figcaption><a href="${src}" target="_blank"><img src="${src}" alt="${title}"></a></figure>`:''
const difference=d=>d?`<p><b>${d.percent.toFixed(3)}% changed</b> · ${d.changed.toLocaleString()} of ${d.total.toLocaleString()} pixels · ${d.width} × ${d.height} · channel tolerance ${d.tolerance}</p>
${shot(d.file,'Changed pixels in pink')}`:''
export function report(r){
 return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>Visual review · Local Coding Desk</title>
<style>
*{box-sizing:border-box}body{font:16px/1.5 system-ui;background:#f2f5f8;color:#142e41;max-width:1100px;margin:auto;padding:3vw}
header,section,details{padding:20px;margin:12px 0;background:white;border-radius:12px;border:1px solid #dfe6ee}header{background:#102e40;color:white}h1{font-size:clamp(22px,3vw,34px);line-height:1.2}
small{letter-spacing:.14em;color:#9be2d9}p,pre{overflow-wrap:anywhere;white-space:pre-wrap}summary,button{cursor:pointer;font-weight:650}summary{padding:5px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:16px}figure{margin:0}img{width:100%;border-radius:8px}figcaption{padding:8px 0}
.pass{color:#006856}.fail{color:#a72414}textarea,select,button{font:inherit;padding:10px;border:1px solid #c1ccd5;border-radius:6px;max-width:100%}textarea{display:block;width:100%;margin:12px 0}button{background:#006856;color:white}
</style><header><small>LOCAL CODING DESK / VISUAL REVIEW</small><h1>${esc(r.goal)}</h1>Automated checks · ${esc(r.status)} &nbsp; / &nbsp; <span id="owner">Owner review · pending</span></header>
<section><b>Completion � ${esc(r.completion?.status||'exploratory only')}</b>
<p>${esc(r.completion?.reasons.join(' � '))}</p>
${r.receipt?'<p>Image code verified � '+esc(r.receipt.model)+' � '+esc(r.receipt.observation)+'</p>':''}
${r.baseline?'<p>Pre-edit revision '+esc(r.baseline.source.head||'unavailable')+' � allowed pixel difference '+esc(r.baseline.maxChangedPercent)+'% � local changes '+esc(String(r.baseline.source.dirty))+'</p><ol>'+r.baseline.requirements.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ol><div class="grid">'+shot('original.png','Pre-edit')+shot(r.before,'Current initial view')+'</div>'+difference(r.baseline.diff)+'<pre>'+esc(JSON.stringify({changedFrom:r.baseline.changes,current:r.initial},null,2))+'</pre>':''}
${r.dialogs?.length?'<pre>'+esc(JSON.stringify(r.dialogs,null,2))+'</pre>':''}</section>
<section><b>${esc(r.page)} · ${r.durationMs} ms</b> · ${esc(r.vision?.mode||'standard')} · ${r.vision?.images.length||0} images prepared for MCP
<p>${esc(r.issues.join(' · '))} ${esc(r.guidance)} ${esc(r.vision?.reason)}</p>
<div class="grid">${shot(r.before,'Initial view')}${shot(r.after,'After interactions')}</div>${difference(r.diff)}<p>Changes include scrolling and overlays. Verify the intended control and outcome.</p></section>
${r.steps.map((x,i)=>`<details ${x.pass===false?'open':''}><summary class="${x.pass===false?'fail':x.pass?'pass':''}">${i+1}. ${x.requirement?"Requirement "+x.requirement+" � ":""}${esc(x.label)} ${x.pass===false?'· Failed':x.pass?'· Passed':''}</summary>
${['check','compare','restore'].includes(x.action)?'<label><input type="checkbox" class="verified"> I reviewed this observation</label>':''}<p>Expected &nbsp; ${esc(x.expected??'—')}</p><p>Observed &nbsp; ${esc(x.actual??'—')}</p><p>${esc(x.category)} · ${x.ms} ms</p>${x.diff?shot(x.diff.first,'Before region')+('<p>Threshold '+x.threshold+'%</p>'):''}${shot(x.image,'Evidence')}${difference(x.diff)}</details>`).join('')}
${r.errors.length||r.blocked.length?'<section class="fail"><b>Errors and blocked requests</b><pre>'+esc([...r.errors,...r.blocked].join('\n'))+'</pre></section>':''}
<section><h2>Review the visible behavior</h2><p>Open the images at full size and compare the actual change with your requirements. This decision is a local note only. It cannot authorize edits, commit or deploy.</p>
<label>Decision <select id="decision"><option value="">Choose…</option><option>Request changes</option>${r.status==='passed'&&r.completion?.status==='ready for owner review'?'<option>Accept visual result</option>':''}</select></label>
<label><textarea id="notes" placeholder="What should change?" rows="3"></textarea></label><button id="save">Download review note</button> <output id="message"></output></section>
<script>
document.querySelector('#save').onclick=()=>{
 const decision=document.querySelector('#decision').value
 const message=document.querySelector('#message')
 if(!decision){message.textContent='Select a decision first.';return}
 if(decision==='Accept visual result'&&document.querySelector('.verified:not(:checked)')){
   document.querySelectorAll('details').forEach(el=>{if(el.querySelector('.verified:not(:checked)'))el.open=true})
   message.textContent='Review each observation before accepting.';return
 }
 const note={decision,notes:document.querySelector('#notes').value,goal:document.querySelector('h1').textContent,run:location.pathname.split('/').at(-2),time:new Date().toISOString()}
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(note,null,2)],{type:'application/json'}))
 a.download='review-'+note.run+'.json';a.click();document.querySelector('#owner').textContent=decision;message.textContent='Export requested. Share feedback in OpenCode.'
}
</script></html>`
}
