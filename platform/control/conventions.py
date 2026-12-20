"""Structural hints only. Never run or import project modules."""
import re,ast
def facts(f,body):
 out=[]
 if f.endswith('.py'):
  try:tree=ast.parse(body)
  except SyntaxError:return []
  for n in tree.body:
   if isinstance(n,ast.Import):out.extend(x.name for x in n.names if x.name in ('pytest','unittest','fastapi','psycopg'))
   if isinstance(n,ast.ImportFrom) and n.module in ('pytest','unittest','fastapi'):out.append(n.module)
  if 'pytest' in out and any(isinstance(n,ast.Assert) for n in ast.walk(tree)):out.append('pytest:assert')
 elif f.endswith(('.ts','.js','.tsx','.jsx','.mjs','.cjs')):
  for fields,module in re.findall(r'''(?m)^\s*import\s+([^;'"{}\n]*\{[^{};'"]{1,250}\}|[\w$]+)\s+from\s+['"](node:test|node:assert(?:/strict)?|react|vitest|@jest/globals|\./[\w.-]+)['"]''',body):
   for name in fields.strip('{} ').split(','):
    match=re.fullmatch(r'(\w{1,48})(?:\s+as\s+(\w{1,48}))?',name.strip())
    if match and len(module)<60:out.append(module+' '+match[1]+(' as '+match[2] if match[2] else ''))
  if 'node:test test' in out and any(x in out for x in ('node:assert strict as assert','node:assert/strict assert','node:assert assert')):
   out.insert(0,'node:test + assert')
   out[1:1]=['assert.'+m for m in ['throws','equal','strictEqual','rejects'] if re.search(r'\bassert\.'+m+r'\s*\(',body)]
 return list(dict.fromkeys(out))[:14]

def mode(repo,files):
 if len(files)!=1:return ''
 tags=repo.get(files[0],[])
 if 'node:test + assert' in tags:return 'node:test'
 if 'pytest:assert' in tags:return 'pytest'
 return ''
def guidance(kind):
 return {'node:test':'Use existing test from node:test and existing assert from node:assert. Reuse imports unchanged. For synchronous errors use assert.throws with an arrow callback. For equality use assert.equal. Describe the concrete inputs and expected results.',
 'pytest':'Use pytest functions, plain assert and pytest.raises for exceptions. Preserve the existing imports.'}.get(kind,'')
def check(kind,text):
 if kind=='node:test':
  if re.search(r'(?i)\b(?:jest|vitest|expect\s*\(|toThrow\b|toBe\b|assert\.toThrow|test\.(?:skip|only|todo)\b)',text):return ['Incompatible Node test API. '+guidance(kind)]
  if re.search(r"""(?i)(?:import|require|add)\b[^;\n]{0,80}\bassert\b[^;\n]{0,24}\bnode:test\b|node:test\s*(?:\.assert|exports assert)|assert\.throws\s*\(\s*\w+\s*\(""",text):return ['Incorrect assertion import or eager invocation. '+guidance(kind)]
 if kind=='pytest' and re.search(r'\b(?:self\.assertRaises|expect\(|assert\.throws|pytest\.assertRaises)',text):return ['Incompatible pytest API. '+guidance(kind)]
 return []
def metrics(log):
 rows=re.findall(r'(?m)^ℹ\s+all files\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|',log)
 if len(rows)==1 and 'end of coverage report' in log:
  values=list(map(float,rows[0]))
  if all(0<=v<=100 for v in values):return dict(zip(('lines','branches','functions'),values))
