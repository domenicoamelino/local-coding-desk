"""Conservative assertion retention and runner evidence for scoped test edits."""
import ast,base64,json,re,tempfile
from pathlib import Path
from collections import Counter
import runtime as rt

def is_test(f):
 return bool(re.search(r'(?:^|/)test_[^/]+\.py$|_test\.py$|\.(?:spec|test)\.[cm]?[jt]sx?$',f))
def inventory(s,f,text):
 rows=[]
 if f.endswith('.py'):
  tree=ast.parse(text)
  for group,prefix in [(tree,'')]+[(c,c.name+'::') for c in tree.body if isinstance(c,ast.ClassDef)]:
   for item in group.body:
    if not isinstance(item,(ast.FunctionDef,ast.AsyncFunctionDef)) or not item.name.startswith('test'):continue
    if any(re.search(r'\b(skip\w*|xfail|expectedFailure)\b',ast.unparse(d),re.I) for d in item.decorator_list):raise ValueError('Skipped test')
    checks=[]
    for node in ast.walk(item):
     if isinstance(node,ast.Assert):checks.append(ast.dump(node.test))
     if isinstance(node,ast.Call):
      name=ast.unparse(node.func)
      if re.search(r'(?:^|\.)(?:skip|skipTest|xfail)$',name):raise ValueError('Skipped test')
      if re.search(r'(?:^|\.)(?:assert\w*|raises)$',name):checks.append(ast.dump(node))
    rows.append((prefix+item.name,checks))
 else:
  tools=rt.space(s)/'js'
  if not (tools/'node_modules/typescript').is_dir():raise ValueError('TypeScript test inspection unavailable')
  if len(text.encode())>54000:raise ValueError('Test file too large')
  script=Path(__file__).with_name('test_inventory.js').read_text()
  src="require('fs').writeFileSync('/tmp/source.ts',Buffer.from('"+base64.b64encode(text.encode()).decode()+"','base64'))\n"+script
  rows=json.loads(rt.container(0,['node','-e',src],mounts=[(tools,'/tools',False)],limit=30))
 if len(dict(rows))!=len(rows):raise ValueError('Duplicate test names')
 return dict(rows)
def compare(s,before,after,log=None):
 errors=[]; evidence=[]
 for f in sorted(before.keys()|after.keys()):
  if not is_test(f) or before.get(f)==after.get(f):continue
  try:
   old=inventory(s,f,before[f]) if f in before else {}
   new=inventory(s,f,after[f])
   if not new:raise ValueError('No supported tests')
  except (ValueError,SyntaxError,KeyError,RuntimeError) as err:
   errors.append('Cannot verify tests in '+f+': '+(str(err)[:80] if type(err)==ValueError else type(err).__name__));continue
  for name,checks in old.items():
   if name not in new:errors.append(f+' restore test '+name)
   elif Counter(checks)-Counter(new[name]):errors.append(f+' restore original assertions in '+name)
  for name,checks in new.items():
   if not checks and name not in old:errors.append(f+' missing assertion in '+name)
   if log is not None:
    if f.endswith('.py'):
     found=re.search(r'(?m)(?:^|/)'+re.escape(f+'::'+name)+r'(?:\[[^\n]*?\])? PASSED\b',log) or re.search(r'(?m)^'+re.escape(name.split('::')[-1])+r' \([^\n]*\) \.\.\. ok$',log)
    else:found=re.search(r'(?m)^\s*(?:✔|✓|ok \d+ -) '+re.escape(name)+r'(?: \([\d.]+ms\))?\s*$',log)
    if not found:errors.append(f+' runner did not confirm '+name)
  evidence.append(dict(file=f,original=len(old),current=len(new),assertions=sum(map(len,new.values())),added=sorted(new.keys()-old.keys())))
 return errors,evidence
