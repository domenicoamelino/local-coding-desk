from pathlib import Path
import textwrap,shutil
back=Path('../../control-state/pre6e1')
for f in ['team.py','conversation.py','traffic.js','recovery.py','smart_bridge.py','platform_mcp.py','test_adaptive.py','test_five.py','test_acceptance.py','test_recovery.py']:
 if not (back/f).exists():shutil.copy2(f,back/f)
def read(f):return (back/f).read_text()
def put(f,s):
 if f.endswith('.py'):compile(s,f,'exec')
 Path(f).write_text(s)
s=read('team.py').replace('import acceptance as ac','import acceptance as ac,architect as arch')
s=s.replace('  v=pm.view(s)',"""  if d.get('architecture')!=arch.route(j['profile']):raise ValueError('Planning settings changed. New approval required.')
  j['architecture']=d['architecture']
  j['steps'][1]['model']=j['architecture']['model']
  v=pm.view(s)""")
i=s.index("   plan=informed(");k=s.index("   finish(plan)",i)
s=s[:i]+"""   plan=arch.run(j,n,request,context,target,signatures,save,clean)
"""+s[k:]
s=s.replace("  if stage in ('Architect','Environment Manager'):", """  arch.assert_valid(j,plan)
  if stage in ('Architect','Environment Manager'):""")
s=s.replace("    changed,result=developer(", """    arch.assert_valid(j,plan)
    if j.get('recoverable') and pm.view(s)['revision']!=rc.read(j['id'])['revision']:raise ValueError('Project memory changed')
    changed,result=developer(""")
s=s.replace("   defects=check_api(signatures,units)","""   defects=check_api(signatures,units)
   scope=steps[1].get('constraints',{}).get('files',[])
   if scope and any(f.removeprefix('/task/') not in scope for f in files):defects.append('Files outside the approved plan scope')""")
put('team.py',s)
s=read('conversation.py').replace("  import acceptance\n","""  import acceptance,architect
  cfg=data['architecture']=architect.route(data['profile'])
""")
s=s.replace("  if a.get('checkpoint')=='yes':","""  constraints=architect.contract(data['prompt'],spec,[])
  detail+='\\nArchitect '+cfg['model']+' · independent validator '+cfg['validator']+' · read-only repository symbols. One replan maximum. No development without validation.'
  if any(constraints.values()):detail+='\\nPlan constraints: '+json.dumps(constraints,ensure_ascii=False)
  if a.get('checkpoint')=='yes':""")
put('conversation.py',s)
s=read('recovery.py').replace("  j,d=inspect(k,s,r['op'])","""  j,d=inspect(k,s,r['op'])
  if not j.get('architecture'):raise ValueError('Legacy checkpoint. New plan required.')""")
put('recovery.py',s)
s=read('traffic.js').replace(" if(x.escalation){", """ if(x.reviews){
  html+='<h3>Independent plan validation</h3><p>'+esc(x.inspected)+' source files inspected · one replan allowed</p><pre>'+esc(JSON.stringify(x.constraints,null,2))+'</pre>'
  html+=x.reviews.map(r=>'<details open><summary>Attempt '+esc(r.attempt)+' · '+esc(r.validator)+' · '+esc(r.state)+'</summary><p>'+esc(r.reason)+'</p><pre>'+esc(r.plan||'')+'</pre></details>').join('')
 }
 if(x.escalation){""")
s=s.replace(" if(j.checkpoint){",""" if(j.architecture){
  const checks=j.steps[1]?.reviews||[],z=checks.at(-1)
  $('head').innerHTML+='<div class=muted>Plan · '+esc(j.architecture.model)+' → '+esc(j.architecture.validator)+' · '+esc(z?.state||'pending')+' · '+checks.length+' attempts</div>'
 }
 if(j.checkpoint){""")
put('traffic.js',s)
s=read('smart_bridge.py').replace('- team adaptive unittest:', '- All new team plans require an independent review before edits. Optional separate lines: Plan files: a.py, test_a.py / Plan fields: order_id / Plan terms: rollback\\n- team adaptive unittest:')
put('smart_bridge.py',s)
put('platform_mcp.py',read('platform_mcp.py').replace('Preserve exact scope. Return the review link','Preserve exact scope and Plan files, Plan fields or Plan terms lines. Plans receive independent review. Return the review link'))

for f in ('test_five.py','test_acceptance.py','test_recovery.py','test_adaptive.py'):
 s=read(f)
 idx=s.index("  j['steps']=") if "  j['steps']=" in s else s.index(" j['steps']=")
 indent='  ' if s[idx:idx+2]=='  ' else ' '
 s=s[:idx]+indent+"j['architecture']=arch_fixture.a.route(j['profile'])\n"+s[idx:]
 s=s.replace("patch.object(t,'api',return_value={})","arch_fixture.fake(),patch.object(t,'api',return_value={})").replace("patch.object(team,'api',return_value={})","arch_fixture.fake(),patch.object(team,'api',return_value={})")
 put(f,"import arch_fixture\n"+s)

