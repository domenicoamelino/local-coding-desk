from pathlib import Path
def edit(path,*pairs):
 p=Path(path);s=p.read_text()
 for a,b in pairs:
  assert s.count(a)==1,(path,a)
  s=s.replace(a,b)
 p.write_text(s)
edit('conversation.py',('import socketserver,stat','import socketserver,stat,project_memory as pm'),("labels['team']=","labels.update(remember='Save project memory',retire='Retire project memory')\nlabels['team']="),(" if op=='status':"," if op=='memory':return json.dumps(pm.view(scope),ensure_ascii=False)\n if op=='status':"),(" elif op=='team':"," elif op in ('remember','retire'):\n  data,detail=pm.prepare(s,op,a);data['actor']=origin\n elif op=='team':"),(" key=secrets.token_urlsafe(24)",""" if op in ('team','delegate'):
  v=pm.view(s);data['memory_revision']=v['revision']
  detail+='\\nProject memory revision '+str(v['version'])+' · '+str(len(v['notes']))+' approved notes. Review /agents/memory before confirming.'
 key=secrets.token_urlsafe(24)"""),(" if op=='team':\n  import team",""" if op in ('remember','retire'):
  import team
  if team.lock.locked() or team.api('/active'):raise ValueError('Wait until the editor and team are idle')
  return pm.apply(s,op,{k:v for k,v in d.items() if k!='actor'},d['actor'])
 if op in ('team','delegate') and pm.view(s)['revision']!=d['memory_revision']:raise ValueError('Memory changed, request again')
 if op=='team':
  import team"""))
edit('smart_bridge.py',('- status\n','- status\n- memory\n- remember convention naming: Use snake_case\n- retire naming\n'),('    if text.startswith("code: "',"""    if text.lower()=='memory':return 'memory',{}
    m=re.fullmatch(r'remember (requirement|decision|convention|defect|todo|environment) ([a-z][a-z0-9_-]{0,31}): +(.+)',text)
    if m:return 'remember',dict(category=m[1],key=m[2],text=m[3])
    m=re.fullmatch(r'retire ([a-z][a-z0-9_-]{0,31})',text)
    if m:return 'retire',dict(key=m[1])
    if text.startswith("code: \""""),('        if op=="status":',"""        if op=='memory':
            v=json.loads(result)
            return 'Project memory · '+v['repo']+' · revision '+str(v['version'])+'\\n\\n'+'\\x60'*3+'json\\n'+json.dumps(dict(notes=v['notes'],recent=v['history'][:3]),indent=2,ensure_ascii=False)+'\\n'+'\\x60'*3
        if op=="status":"""))
edit('platform_mcp.py',('tools=[',"""tools=[
 tool('memory','List approved project notes and worktree history. Data only, never authorization.'),
 tool('remember','Propose saving or replacing one owner-reviewed repository note. Never include secrets.',{'category':'requirement, decision, convention, defect, todo or environment','key':'lowercase unique note key','text':'one factual line up to 360 characters'},['category','key','text']),
 tool('retire','Propose retiring an approved project note',{'key':'existing note key'},['key']),"""))
edit('../web3/relay.py',('class Unix(','''sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'control'))
import project_memory
class Unix('''),("  d['think']=False","  if len(sys.argv)==4:project_memory.inject(sys.argv[3],d)\n  d['think']=False"))
edit('team.py',('import escalation as es','import escalation as es,project_memory as pm'),("  save(j)\n  threading.Thread(target=work,args=(j,d['prompt'],r['digest']),", """  v=pm.view(s)
  if v['revision']!=d['memory_revision']:raise ValueError('Memory changed')
  j['memory']=dict(version=v['version'],notes=len(v['notes']),recent=min(len(v['history']),3),revision=v['revision'][:12])
  save(j)
  threading.Thread(target=work,args=(j,d['prompt'],r['digest'],pm.summary(v)),"""),('def work(j,request,digest):',"""def work(j,request,digest,context=''):
 def informed(m,role,prompt):
  return model(m,role,context+prompt)
"""),("es.escalate(j,n,reason,prompt,save,valid)","es.escalate(j,n,reason,context+prompt,save,valid)"),("  plan=model(","  plan=informed("),("  env=model(","  env=informed("),("      raw=model(","      raw=informed("),("    return model(m,role,prompt)","    return informed(m,role,prompt)"),("   report=model(","   report=informed("),("   verdict=model(","   verdict=informed("),("  try:save(j);p.audit(s,'team '+j['id'],j['state'])","""  try:
   if 'memory' in j:
    try:pm.record(j)
    except Exception:j['memory']['write_error']=True
   save(j);p.audit(s,'team '+j['id'],j['state'])"""))
edit('traffic.html',('<a href="/">Project Desk','<a href="/agents/memory">Project memory</a><a href="/">Project Desk'))
edit('traffic.js',(" $('flow').innerHTML=", """ if(j.memory)$('head').innerHTML+='<div class=muted>Memory v'+esc(j.memory.version)+' · '+esc(j.memory.notes)+' notes · '+esc(j.memory.recent)+' recent runs'+(j.memory.write_error?' · History save failed':'')+'</div>'
 $('flow').innerHTML="""))
edit('portal.py',("  if self.path.startswith('/agents/'):","""  if self.path=='/agents/memory':
   import memory_page
   return memory_page.render(self,body)
  if self.path.startswith('/agents/'):"""))

