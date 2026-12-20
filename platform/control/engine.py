"""Resolve supported changes against current source. Only patch_worker writes."""
import ast,json,re,tempfile,hashlib
from pathlib import Path
import runtime as rt
def event(n,method,result):
 n.setdefault('editing',[]).append(dict(method=method,result=result))
def duplicate(rows):
 # Messages newest first. Reads do not erase a prior failed anchor.
 seen=set()
 for msg in rows:
  if msg.get('type') in ('user','idle'):break
  for x in reversed(msg.get('content',[])):
   if x.get('name') not in ('edit','write'):continue
   st=x.get('state',{})
   if st.get('status')=='completed':return
   if x.get('name')!='edit' or st.get('status')!='error':continue
   error=st.get('error')
   if not isinstance(error,dict) or error.get('type')!='tool.execution' or 'Could not find oldString' not in str(error.get('message','')):continue
   v=st.get('input') or {}
   if not isinstance(v,dict):continue
   path,old=v.get('path'),v.get('oldString')
   if not isinstance(path,str) or not isinstance(old,str) or not old.strip():continue
   key=(path,old)
   if key in seen:return v
   seen.add(key)
def parse(s,f,text):
 if len(text.encode())>128000:raise ValueError('Source too large')
 if f.endswith('.py'):
  tree=ast.parse(text);compile(tree,f,'exec')
  out=[]
  for n in ast.walk(tree):
   if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and isinstance(n.value,(ast.List,ast.Tuple)):
    a=n.value
    if all(isinstance(v,ast.Constant) and type(v.value)==str for v in a.elts):
     out.append([n.targets[0].id,[v.value for v in a.elts],ast.get_source_segment(text,a),ast.get_source_segment(text,n)])
  return out
 tools=rt.STATE/'projects'/rt.name(s)/'js'
 if tools.resolve()!=tools or not (tools/'node_modules/typescript').is_dir():raise ValueError('Project TypeScript compiler required')
 rt.admit(512,128)
 with tempfile.TemporaryDirectory(dir=tools.parent.parent) as tmp:
  p=Path(tmp);(p/'input.json').write_text(json.dumps([Path(f).name,text]))
  script=Path(__file__).with_name('structure.js').read_text()
  try:return json.loads(rt.container(0,['node','-e',script],mounts=[(tools,'/tools',False),(p,'/src',False)],limit=30))
  except (RuntimeError,ValueError):raise ValueError('TypeScript syntax or parser check failed') from None
def directive(request):
 m=re.fullmatch(r'Exact patch\. Edit only [\w./-]+\. Append string ([A-Za-z][A-Za-z0-9_-]{0,48}) to array ([A-Za-z_]\w{0,60})\.?',request.strip())
 return (m[2],m[1]) if m else None
def append(s,f,text,key,value):
 if not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,48}',value):raise ValueError('Unsupported literal')
 rows=[r for r in parse(s,f,text) if r[0]==key]
 if len(rows)!=1:raise ValueError('Missing or ambiguous collection')
 _,values,raw,line=rows[0]
 if not re.fullmatch(r"(?:const\s+)?"+re.escape(key)+r"\s*=\s*"+re.escape(raw)+r";?",line):raise ValueError('Unsupported declaration')
 if value in values or not values or raw[0] not in '[(' or raw[-1] not in '])' or text.count(line)!=1 or line.count(raw)!=1:raise ValueError('Duplicate value or uncertain source')
 if not re.fullmatch(r"""[\[(]\s*(?:['"][A-Za-z0-9_-]+['"]\s*,\s*)*['"][A-Za-z0-9_-]+['"]\s*,?\s*[\])]""",raw):raise ValueError('Only simple string collections supported')
 q=raw[1:].lstrip()[0]
 body=raw[:-1].rstrip()
 new=body+(' ' if body.endswith(',') else ', ')+q+value+q+raw[len(body):]
 replacement=line.replace(raw,new)
 candidate=text.replace(line,replacement,1)
 if [r[1] for r in parse(s,f,candidate) if r[0]==key]!=[values+[value]]:raise ValueError('Unexpected collection result')
 return dict(file=f,old=line,new=replacement)
def resolve(s,f,text,edits,n):
 result=[]
 for edit in edits:
  if edit['file']!=f:raise ValueError('Wrong target')
  old,new=edit['old'],edit['new']
  if not old or not new or old==new:raise ValueError('Empty or unchanged')
  if old.startswith((' ','\t')) and '\n' not in old and text.count(old)==1 and text.count(old.lstrip(' \t'))!=1:raise ValueError('Ambiguous indentation')
  if text.count(old)==0:
   a,b=old.lstrip(' \t'),new.lstrip(' \t')
   if not a or not b or any(x in old+new for x in '\r\n') or old[:-len(a)]!=new[:-len(b)] or text.count(a)!=1:raise ValueError('No unique indentation match')
   if not any(r[3]==a for r in parse(s,f,text)):raise ValueError('Unverified collection declaration')
   if not any(r[3]==b for r in parse(s,f,text.replace(a,b,1))):raise ValueError('Invalid replacement declaration')
   event(n,'Exact anchor missing','Matched one parsed declaration without its indentation')
   edit=dict(file=f,old=a,new=b)
  result.append(edit)
 return result
def commit(s,scope,current,packet,out,n,check,root):
 import exact_patch as x,reliability as rel
 f=packet['name'];text=current['files'][f]
 if root!=rt.TASKS/s/'tree' or root.resolve()!=root:raise ValueError('Invalid worktree')
 parse(s,f,out)
 event(n,'Syntax verified','Candidate staged in memory')
 check()
 if rel.capture(s,scope)!=current:raise ValueError('Stale workspace')
 x.sandbox(root,packet)
 try:
  actual=rel.capture(s,scope)
  if actual['hashes']!={**current['hashes'],f:packet['after']} or actual['files'][f]!=out:raise ValueError('Post-write mismatch')
  parse(s,f,actual['files'][f])
 except Exception:
  # CAS reversal only when the exact engine output is still present.
  now=rel.capture(s,scope)
  if now['files'].get(f)!=out:raise ValueError('Later edit detected. No rollback attempted.')
  reverse=dict(name=f,edits=[[out,text]],before=packet['after'],after=packet['before'])
  x.sandbox(root,reverse)
  if rel.capture(s,scope)['files'][f]!=text:raise ValueError('Rollback verification failed')
  event(n,'Rollback','Restored pre-edit bytes')
  raise ValueError('Post-write verification failed. Edit reverted.')
 event(n,'Sandbox commit','Verified source hash and syntax')
def recover(j,n,scope,before,failed,check):
 import exact_patch as x,reliability as rel
 s=j['project'];f='main.tsx';cat=j['full']['category']
 if s!='expense-validation' or not cat or f not in scope or failed.get('path') not in (f,'/task/'+f):raise ValueError('Unsupported recovery target')
 current=rel.capture(s,scope);rel.delta(before,current,scope)
 if before['files'][f]!=current['files'][f]:raise ValueError('Recovery target changed')
 text=current['files'][f]
 if failed['oldString'].strip() not in [r[3] for r in parse(s,f,text) if r[0]=='categories']:raise ValueError('Anchor is not the category declaration')
 edit=append(s,f,text,'categories',cat)
 packet,out=x.prepare(f,text,[edit])
 commit(s,scope,current,packet,out,n,check,rt.task(s))
 n['patch']=dict(file=f,edits=1,attempts=1,before=packet['before'][:16],after=packet['after'][:16])
def facts(s,request):
 """Narrow observations, never infer authority from repository text."""
 op=directive(request)
 if s!='expense-validation' or not op or op[0]!='categories':return ''
 import reliability as rel
 files=rel.capture(s,['main.tsx','api.py'])['files']
 ui=files['main.tsx']
 rows=[r for r in parse(s,'main.tsx',ui) if r[0]=='categories']
 if len(rows)!=1:return ''
 summary=['Existing categories array found. Requested string already present: '+str(op[1] in rows[0][1])]
 if 'name="category">{categories.map(' in ui and "category:d.get('category')" in ui and 'category:string' in ui and '<aside>{categories.map(' in ui:
  summary.append('Row.category is string. Form selector and monthly breakdown both map categories. Form sends selected value directly.')
 tree=ast.parse(files['api.py'])
 for cls in tree.body:
  if isinstance(cls,ast.ClassDef) and cls.name=='Expense':
   for n in cls.body:
    if isinstance(n,ast.AnnAssign) and getattr(n.target,'id',None)=='category' and isinstance(n.value,ast.Call) and getattr(n.value.func,'id',None)=='Field':
     for kw in n.value.keywords:
      if kw.arg=='pattern' and isinstance(kw.value,ast.Constant) and isinstance(kw.value.value,str) and re.fullmatch(r'\^\([A-Za-z|]+\)\$',kw.value.value):
       summary.append('Expense.category validation pattern permits requested value: '+str(op[1] in kw.value.value[2:-2].split('|')))
 return ' Observed structural facts: '+' '.join(summary)+' Fixed worker appends one string. No backend changes or database required for this source edit.'
