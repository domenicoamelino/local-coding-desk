from pathlib import Path
src=Path('../../control-state/phase6e3/control')
def sub(old,new):
 global s
 assert old in s,old
 s=s.replace(old,new)
s=(src/'conversation.py').read_text()
sub('import expense_contract as ec','import feature_range as ec,reliability as rel')
sub("  constraints=architect.contract", """  data['reliability']=rel.configure(data['prompt'])
  if data['reliability']['range']:
   gate='Independent expense v2 checks '+profile[:16]+' - v1 plus four first_day and last_day cases. '+('Check API dates against PostgreSQL.' if data['suite']=='python' else 'Check rangeMessage and form wiring. Browser review follows separately.')
   detail=gate+detail[detail.index('\\nAllow isolated'):]
  constraints=architect.contract""")
sub("  if any(constraints.values())", """  if data['reliability']['range'] and constraints['files']!=ec.SCOPES[data['suite']]:raise ValueError('Specify exact approved range files')
  detail+='\\nModel capacity wait up to 420s per stage. Preserve existing public definitions in scoped code. One correction including stalled edits.'
  if data['profile']!='gemma' and constraints['files']:detail+=' Text-only Qwen3-Coder 30B edit advice. Only the OpenCode Developer edits.'
  if any(constraints.values())""")
Path('conversation.py').write_text(s)
s=(src/'team.py').read_text()
sub('import acceptance as ac','import reliability as rel,feature_range as feature\nimport acceptance as ac')
sub("  j['architecture']=d['architecture']", """  if d.get('reliability')!=rel.configure(d['prompt']):raise ValueError('Developer settings changed. New approval required.')
  j['reliability']=d['reliability']
  j['architecture']=d['architecture']""")
sub('import expense_contract as ec','import feature_range as ec')
sub(" def informed(m,role,prompt):", """ protected=bool(j.get('reliability'))
 def admit(m):
  if protected:rel.wait(j,n,m,digest,save,p.active,p.fingerprint,lambda:api('/active'))
 def planning(m,*args,**kw):
  admit(m)
  return arch.infer(m,*args,**kw)
 def informed(m,role,prompt):
  admit(m)""")
sub('target,signatures,save,clean)','target,signatures,save,clean,planning)')
sub("  feedback=resume.get('feedback','');files=resume.get('files',[])", """  scope=steps[1].get('constraints',{}).get('files',[])
  original=rel.baseline(j,scope,request,digest) if protected and scope else None
  if original:
   steps[1]['baseline']=len(original['files'])
   if j.get('range_seal'):steps[1]['range_check']=j['range_seal'][:16]
   save(j)
  feedback=resume.get('feedback','');files=resume.get('files',[])
  ok=resume.get('gate_ok',False);log=feedback;code=''
  if original:
   after=rel.capture(s,scope)
   files=rel.delta(original,after,scope)""")
sub("    changed,result=developer(j,", """    if original:
     if attempt:
      feedback='MANDATORY recovery: address only the failures below. Preserve valid changes.\\n'+feedback[:3300]+'\\nCurrent to original diff for reference ONLY. Restore lost code exactly, keep intended changes:\\n'+rel.context(original,after,clean)
     feedback+=rel.suggestion(j,n,original,after,request,feedback,admit,clean)
    admit(G)
    if p.fingerprint(s)!=digest:raise ValueError('Workspace changed before editing')
    stalled=False
    try:
     changed,result=developer(j,""")
sub("    files=list(dict.fromkeys(changed+files))", """    except ValueError as ex:
     if not original or not str(ex).startswith('Five consecutive failed edits') or attempt:raise
     for _ in range(15):
      if not api('/active'):break
      time.sleep(1)
     else:raise ValueError('Interrupted editor did not become idle')
     stalled=True;changed=[];result='Stalled edit session interrupted. Review partial changes.'
    if original:
     after=rel.capture(s,scope)
     files=rel.delta(original,after,scope)
    else:files=list(dict.fromkeys(changed+files))""")
sub("    finish('Files: '+', '.join(files)+'\\n'+result)", """    finish('Files: '+', '.join(files)+'\\n'+result,'failed' if stalled else 'done')
    if stalled:
     for step in steps[-2:]:step.update(state='skipped',output='Stalled editor')
     feedback='Five failed edits. Re-read the current files. Use a fresh unique anchor. '+str(rel.defects(original,after,j['reliability']['range']))
     passed=False;ok=False;log=feedback
     continue""")
sub('   defects=check_api(signatures,units)',"""   defects=check_api(signatures,units)
   if original:
    defects+=rel.defects(original,after,j['reliability']['range'])
    if not files:defects.append('No actual changes')
    n['regression']=defects.copy() or ['Scoped definitions and file boundaries checked']""")
sub('    accepted,independent=ec.check(s,suite,files)',"""    if j.get('range_seal'):
     accepted,independent=feature.verify(s,suite,files,j['range_seal'])
    else:accepted,independent=feature.ec.check(s,suite,files)""")
sub("   feedback='Correction requested. Preserve valid changes. '+report+'\\n'+log+'\\n'+verdict", """   feedback=clean('Correction requested. Preserve valid changes. '+str(defects)+'\\n'+log+'\\n'+verdict+'\\n'+report)""")
sub("  j['state']='failed';finish", "  j.pop('waiting',None);j['state']='failed';finish")
Path('team.py').write_text(s)
s=(src/'traffic.js').read_text()
sub(' if(j.memory)',""" if(j.waiting)$('head').innerHTML+='<div class=muted>Waiting for '+esc(j.waiting.model)+' · '+esc(j.waiting.reason)+' · '+esc(j.waiting.elapsed)+'s</div>'
 if(j.memory)""")
sub(' if(x.reviews){',""" if(x.wait_seconds)html+='<p>Capacity wait · '+esc(x.wait_seconds)+'s</p>'
 if(x.specialist)html+='<p>Developer advice · '+esc(x.specialist)+' · '+esc(x.proposal||'checking')+'</p>'
 if(x.regression)html+='<p>'+esc(x.regression.join(' · '))+'</p>'
 if(x.range_check)html+='<p>Four independent date range checks sealed before editing · '+esc(x.range_check)+'</p>'
 if(x.reviews){""")
Path('traffic.js').write_text(s)
