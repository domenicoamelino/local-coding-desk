import os,subprocess as sp,time,pathlib,json,sys,urllib.request as u
P=pathlib.Path
root=P('../benchmarks/b').resolve()
models=['qwen3:14b','qwen3.5:9b-q8_0','qwen3.5:27b-q4_K_M','qwen3-coder:30b','gemma4:26b','devstral-small-2:24b']
def run(args,**kw):return sp.run(args,stdin=sp.DEVNULL,**kw)
def ps():return json.load(u.urlopen('http://127.0.0.1:11435/api/ps'))['models']
tasks=[('''Repair invoice.py and add tests in test_invoice.py. Prices and return values are integer cents. total(lines, discount=0) applies an integer percent discount from 0 to 100 inclusive to the subtotal, rounding the final cents half up. Raise ValueError outside range. Add tests for 0,100,-1,101 and 25% off 10 cents.''',{'invoice.py':'def total(lines):\n    return sum(price * qty for price, qty in lines)\n','test_invoice.py':'''import unittest
from invoice import total
class Tests(unittest.TestCase):
    def test_base(self):
        self.assertEqual(total([(125, 2)]), 250)
    def test_rounding(self):
        self.assertEqual(total([(5, 1)], discount=10), 5)
'''}),('''Fix the CSV orders import pipeline. parser.py parse(text) returns list of (trimmed case-sensitive sku, positive integer qty) tuples in input order. Skip blank lines. Use csv with header sku,qty. Reject empty sku, nonpositive or noninteger qty and wrong data column count with ValueError. orders.py totals(text) must sum repeated SKUs. Add tests for quoted commas, duplicates and invalid rows to test_orders.py.''',{'parser.py':'''def parse(text):
    return [tuple(line.split(',')) for line in text.splitlines()[1:]]
''','orders.py':'''from parser import parse
def totals(text):
    return dict(parse(text))
''','test_orders.py':'''import unittest
from orders import totals
class Tests(unittest.TestCase):
    def test_orders(self):
        self.assertEqual(totals("sku,qty\\na,2\\na,3"), {"a":5})
'''})]
for i in map(int,sys.argv[1:]):
 m=models[i]
 print(time.ctime(),m,flush=True)
 with open(root/f'retry{i}.log','w') as f:
  if run(['python3','-u','probes.py',m],stdout=f,stderr=sp.STDOUT).returncode:continue
 for j,(prompt,files) in enumerate(tasks[:1]):
  case=f"retry{i}-{j}";d=root/case;d.mkdir();w=d/'tree'
  run(['git','init','-q',d/'base'],check=True)
  run(['git','-C',d/'base','worktree','add','--orphan','-b','trial',w],check=True)
  for n,s in files.items():(w/n).write_text(s)
  run(['git','add','.'],cwd=w,check=True)
  env=dict(os.environ,CASE=case,MODEL=m)
  prompt+=' Read all files, give a short plan and run exactly python3 -B -m unittest -v before edits. Keep original tests unchanged. Run the same command after edits, fix failures and report briefly. No Git. Use tools immediately.'
  (d/'prompt').write_text(prompt)
  assert any(x['name']==m and x['context_length']==32768 for x in ps())
  t=time.monotonic()
  with open(d/'events','w') as f,open(d/'err','w') as e:
   r=run(['./trial','/oc','run','--standalone','--format','json',prompt],env=env,stdout=f,stderr=e)
  (d/'result').write_text(json.dumps([r.returncode,time.monotonic()-t,ps()]))
  with open(d/'check','w') as f:
   for cmd in [['-m','unittest','-v'],['-c',P(['verify.py','csvcheck.py'][j]).read_text()]]:
    run(['./trial','python3','-B',*cmd],env=env,stdout=f,stderr=sp.STDOUT)
  print(case,(d/'result').read_text()[:30],flush=True)
