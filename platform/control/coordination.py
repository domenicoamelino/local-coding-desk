"""Cross-layer checks for the approved expense starter. Other applications require review."""
import re,ast,hashlib
from pathlib import Path
import questions as q
FILES=['api.py','api_test.py','main.tsx','money.ts','money.test.ts','summary.py','test_summary.py']
def structural(f,body):
 out=[]
 if f.endswith('.py'):
  try:tree=ast.parse(body)
  except SyntaxError:return []
  for x in ast.walk(tree):
   if isinstance(x,ast.FunctionDef) or isinstance(x,ast.AsyncFunctionDef):
    if not x.name.startswith(('_','test')) and x in tree.body:
     args=[v.arg for v in x.args.posonlyargs+x.args.args]
     if x.args.vararg:args.append('*'+x.args.vararg.arg)
     args.extend(v.arg for v in x.args.kwonlyargs)
     if x.args.kwarg:args.append('**'+x.args.kwarg.arg)
     if len(args)<=12 and not re.search('(?i)secret|token|key|password|credential',x.name+str(args)):
      out.append(('helper '+x.name+'('+', '.join(args)+')')[:160])
    for d in x.decorator_list:
     if isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute) and d.func.attr in ('get','put','post','patch','delete') and d.args and isinstance(d.args[0],ast.Constant) and re.fullmatch(r'/[\w/{}/-]{1,80}',str(d.args[0].value)):
      out.append(d.func.attr.upper()+' '+d.args[0].value)
   if isinstance(x,ast.Constant) and isinstance(x.value,str):
    for table,cols in re.findall(r'(?i)CREATE TABLE (?:IF NOT EXISTS )?([a-z_]\w*)\s*\(([^)]{1,600})\)',x.value):
     out.append('table '+table+'('+','.join(re.findall(r'(?:^|,)\s*([a-z_]\w*)\s+',cols))+')')
  if any(v.startswith(('GET ','POST ')) for v in out):
   out+=['field '+n.target.id+':'+n.annotation.id for cls in tree.body if isinstance(cls,ast.ClassDef) for n in cls.body if isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name) and isinstance(n.annotation,ast.Name)]
 if f.endswith(('.tsx','.jsx','.ts','.js')):
  out+=['component '+v for v in re.findall(r'\bfunction\s+([A-Z]\w{0,55})\s*\(',body)]
  out+=['fetch '+v for v in re.findall(r"""fetch\(['"](/[\w/-]{1,80})['"]""",body)]
  out+=['control '+v for v in re.findall(r"""<(?:input|select)\b[^>]{0,150}\bname=['"](\w{1,40})['"]""",body)]
 return list(dict.fromkeys(out))[:14]

def contract(s,suite,text):
 if s!='expense-validation' or suite not in ('python','node'):return None
 explicit=text.startswith('Full stack. ')
 if not explicit and not (re.search(r'(?i)\bcategor(?:y|ies)\b',text) and re.search(r'(?i)\b(choose|select|dropdown|breakdown|form)\b',text) and re.search(r'(?i)\b(saved?|persist\w*|stor\w*|reload|recurring)\b',text)):return None
 match=re.findall(r"\b(?i:choose|select|add|called|named)\s+(?:a |an )?['\"‘“]?([A-Z][a-zA-Z]{1,28})\b",text)
 names=set(match)-{'Expense','New','The','Monthly'}
 name=next(iter(names)) if len(names)==1 else None
 name=name if re.search(r'(?i)\bcategory\b',text) else None
 return dict(category=name,files=FILES,version=hashlib.sha256(Path(__file__).read_bytes()+Path(__file__).with_name('browser_check.py').read_bytes()+Path(__file__).with_name('probe.js').read_bytes()).hexdigest())

def verify(plan,repo,full,req):
 err=[]
 known={v for tags in repo.values() for v in tags if re.match('^(GET|POST|DELETE|PUT|PATCH) /',v)}
 text=' '.join(plan['api']+plan['steps'])
 if known and not re.search(r'(?i)\b(new|create|add|replace|change)\s+(?:a |the )?(?:new )?(endpoint|route|API)\b',req):
  for route in re.findall(r'\b(?:GET|POST|PUT|PATCH|DELETE) /[\w/{}/-]+',text):
   if route not in known:err.append('Unverified route '+route+'. Existing routes '+str(sorted(known)))
 if not full:return err
 f=set(plan['files'])
 if f-set(FILES):err.append('Only existing starter files are approved')
 if not {'api.py','main.tsx'}<=f or not f.intersection({'api_test.py','money.test.ts','test_summary.py'}):err.append('Missing backend, form or tests. Include api.py, main.tsx and regression tests in files.')
 if full['category']:
  if 'api_test.py' not in f:err.append('Add a backend category test in api_test.py')
  if full['category'] not in text:err.append('Missing requested category in steps')
  if not __import__('milestone').monthly('\n'.join(plan['steps'])):err.append('Plan the monthly category breakdown')
  if not re.search(r'(?i)(dropdown|select|form|picker)',text):err.append('Plan the category selector')
  if not re.search(r'(?i)(reject|unknown|invalid)',str(plan['tests'])):err.append('Test unknown category rejection')
  if re.search(r'\bday\s*:\s*int\b',text) and 'field day:date' in repo.get('api.py',[]):err.append('day is a date')
 return err

def denied(rows):
 if not rows or rows[0].get('type')=='idle':return False
 failures=0
 for m in rows:
  if m.get('type')=='user':break
  for x in reversed(m.get('content',[])):
   if x.get('type')!='tool' or not x.get('name'):continue
   st=x.get('state',{})
   if st.get('status') in ('running','pending'):continue
   err=st.get('error')
   if st.get('status')=='error' and isinstance(err,dict) and err.get('type')=='permission.rejected':
    failures+=1
    if failures>=3:return True
   elif x['name'] in ('write','edit') and st.get('status')=='completed':return False
 return False

def checks(s,full,changed):
 import runtime as rt, browser_check,expense_contract as ec
 if s!='expense-validation':raise ValueError('Wrong acceptance fixture')
 errors=[];notes=[]
 if not {'main.tsx','api.py'}<=set(changed) or not any(f in changed for f in ('api_test.py','money.test.ts','test_summary.py')):errors.append('Missing backend, form or regression test change')
 cat=full['category']
 if cat:
  if 'api_test.py' not in changed:errors.append('No category regression test')
  d=rt.space(s)
  # Reuse the independent calendar oracle with a category-specific input and invalid case.
  code=ec.BACK.replace("'Home'",repr(cat)).replace("   before=", """   assert (await client.post(url,json=dict(row,category='InvalidFixture999'))).status_code==422
   before=""")
  try:
   result=rt.container(1,['python','-B','-c',code],mounts=[(rt.task(s),'/app',False),(d/'py','/deps',False),(d/'socket','/db',False)],env=['PYTHONPATH=/deps:/app','PGHOST=/db','PGUSER=expense_app','PGDATABASE=expenses'],limit=50)
   if not result.strip().startswith('PASS '):raise ValueError()
   notes.append('PASS requested category, invalid input, storage, monthly sums and recurrence')
  except Exception:errors.append('Category API acceptance failed or unavailable')
 try:notes.append(browser_check.probe(s,cat or 'Home'))
 except Exception:errors.append('Browser check failed or unavailable. Verify selector, transaction, breakdown and monthly total.')
 return errors,notes
