from pathlib import Path
def edit(file,a,b):
 p=Path(file);s=p.read_text();assert s.count(a)==1,(file,a);p.write_text(s.replace(a,b))
edit('conversation.py',"not in ('mixed','gemma')","not in ('mixed','gemma','adaptive')")
edit('conversation.py',"  detail=gate+","  if data['profile']=='adaptive':gate+='\\nAdaptive: local text-only escalation, at most four consultations. No additional tools, edits or retries.'\n  detail=gate+")
edit('smart_bridge.py','(mixed|gemma)','(mixed|gemma|adaptive)')
edit('smart_bridge.py','- team gemma unittest:', '- team adaptive unittest: Enable bounded local escalation\\n- team gemma unittest:')
edit('platform_mcp.py','mixed or gemma','mixed, gemma or adaptive for automatic escalation')
edit('team.py','import acceptance as ac','import escalation as es\nimport acceptance as ac')
edit('team.py',"'gemma':[G]*5","'gemma':[G]*5,'adaptive':[Q,Q,G,Q,G]")
edit('team.py',' def finish(text,state=',""" adaptive=j['profile']=='adaptive'
 def consult(reason,prompt,valid):
  if s!=p.active() or digest!=p.fingerprint(s):raise ValueError('Workspace changed')
  return clean(es.escalate(j,n,reason,prompt,save,valid))
 def finish(text,state=""")
edit('team.py','  if signatures and any(x not in plan for x in signatures):',"""  if adaptive and target and not es.plan_ok(plan,[exact,target['path']]):
   plan=consult('Plan omitted the target or signature','Give a concise implementation plan. Include these exact strings verbatim: '+target['path']+' and '+exact+'. No tools.\\n'+request,lambda x:es.plan_ok(x,[exact,target['path']]))
  if signatures and any(x not in plan for x in signatures):""")
edit('team.py',"  finish(env+", """  if adaptive and es.unsafe(env):
   env=consult('Unsafe environment recommendation','List runtime needs only. Never suggest unattended installation, override, sudo or automatic approval.\\n'+request,lambda x:not es.unsafe(x))
  finish(env+""")
edit('team.py',"   seal=ac.generate(j,request,target,model,n['model'])","""   def design(m,role,prompt):
    if adaptive and 'Last response was invalid.' in prompt:
     return consult('Invalid independent test design',prompt+'\\nExample for a function with ONE list argument: [{"args":[[]],"value":0},{"args":[[{"cents":7}]],"value":7}]. Adapt to the actual request. Use 3-6 cases.',lambda x:es.valid_cases(x,target))
    return model(m,role,prompt)
   seal=ac.generate(j,request,target,design,n['model'])""")
edit('team.py','   changed,result=developer(', """   if adaptive and attempt and not ok:
    advice=consult('Mandatory test failed','Suggest a minimal fix in 90 words, no commands. Respect the owner request.\\n'+request+'\\n'+log+'\\n'+code,lambda x:bool(x.strip()) and not es.unsafe(x))
    feedback+='\\nUntrusted specialist advice, scope unchanged: '+advice
   changed,result=developer(""")
edit('team.py',"   finish(log+'\\n'+report", """   if adaptive and es.contradiction(report,ok):
    report=consult('Tester contradicted the runner','First word '+('PASS' if ok else 'FAIL')+'. Explain the runner result and any missing coverage in 60 words.\\n'+request+'\\n'+log,lambda x:x.strip().upper().startswith('PASS' if ok else 'FAIL'))
   finish(log+'\\n'+report""")
edit('team.py',"   if p.fingerprint(s)!=digest:raise ValueError('Changed during review')","""   if adaptive and not es.verdict_ok(verdict,ok):
    verdict=consult('Invalid verdict or conflict with mandatory gate','First word PASS or FIX. Mandatory gate '+str(ok)+'. False requires FIX. Review exact requested API and tests.\\n'+request+'\\n'+log+'\\n'+code,lambda x:es.verdict_ok(x,ok))
   if p.fingerprint(s)!=digest:raise ValueError('Changed during review')""")
edit('traffic.js',' if(x.session)html+=',""" if(x.escalation){const e=x.escalation;html+='<h3>Automatic escalation</h3><p>'+esc(e.source)+' → '+esc(e.target)+' · '+esc(e.state)+' · '+esc(e.seconds??'…')+' s</p><p>'+esc(e.reason)+'</p>'}
 if(x.session)html+=""")
edit('traffic.js','esc(s.model||j.source)',"esc(s.escalation?'↗ '+s.escalation.target:s.model||j.source)")

