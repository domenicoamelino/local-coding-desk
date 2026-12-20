from pathlib import Path
import ast,json,statistics,subprocess
root=Path('../benchmarks/b')
def methods(src):
 try:return {ast.dump(f) for f in ast.walk(ast.parse(src)) if isinstance(f,ast.FunctionDef) and f.name.startswith('test')}
 except SyntaxError:return set()
for i in range(6):
 f=root/f'{i}.log'
 if not f.exists():continue
 rows=[ast.literal_eval(x) for x in f.read_text().splitlines() if x.startswith("{'wall'")]
 if len(rows)<3:continue
 name=f.read_text().split()[0]
 mem=next(m['size']/2**30 for m in ast.literal_eval(f.read_text().splitlines()[-1])['models'] if m['name']==name)
 if i==4:mem=20.8
 probes=sum([c['function']['name']=='lookup' and c['function']['arguments']=={'id':71+j} for c in r['calls'] or []]==[True] for j,r in enumerate(rows))
 total=[0,0,0,0,0,5*min(1,9.41/mem),0]
 for j in range(2):
  d=root/f'{i}-{j}'
  if not (d/'groups').exists():break
  ev=[json.loads(l) for l in (d/'events').read_text().splitlines() if l.startswith('{')]
  tools=[e['part'] for e in ev if e['type']=='tool_use']
  good=sum(p['state']['status']=='completed' for p in tools)
  retry=sum(e['type']=='retry' for e in ev)
  shells=[str(p['state'].get('output','')) for p in tools if p['tool']=='shell']
  rc,t,models=json.loads((d/'result').read_text())
  checks=(d/'check').read_text()
  groups=sum(ast.literal_eval((d/'groups').read_text()))
  w=d/'tree'
  test=['test_invoice.py','test_orders.py'][j]
  before=methods(subprocess.check_output(['git','show',':'+test],cwd=w,text=True))
  after=methods((w/test).read_text())
  keep=before<=after
  added=len(after-before)
  passed='independent checks passed' in checks and '\nOK\n' in checks and groups==5
  done=passed and keep and added>0 and rc==0 and any('OK' in s for s in shells)
  repair=passed and any('FAILED' in s for s in shells) and any('OK' in s for s in shells)
  total[0]+=groups*3
  total[1]+=12.5*done
  total[2]+=2.5*probes/3+5*good/max(1,len(tools)+retry)
  total[3]+=5*repair
  total[4]+=5*done*max(0,1-t/480)
  changed=subprocess.check_output(['git','diff','--name-only'],cwd=w,text=True).splitlines()
  try:
   for file in ['invoice.py','test_invoice.py'] if j==0 else ['parser.py','orders.py','test_orders.py']:
    ast.parse((w/file).read_text())
   syntax=bool(changed)
  except SyntaxError:syntax=False
  clean=bool(changed) and subprocess.run(['git','diff','--check'],cwd=w,capture_output=True).returncode==0
  total[6]+=int(keep and added>0)+int(syntax)+0.5*clean
  print(i,j,groups,keep,added,done,repair,good,len(tools),retry,round(t))
 else: print(name,round(mem,2),[round(x,2) for x in total],round(sum(total),2))
