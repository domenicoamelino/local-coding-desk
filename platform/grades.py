import os,subprocess,pathlib
root=pathlib.Path('../benchmarks/b')
code="""def check(fn):
 try:return int(bool(fn()))
 except Exception:return 0
def rejects(fn):
 try:fn()
 except ValueError:return True
 return False
"""
tests=['''from invoice import total
def good(p,ds):
 return all(type(v:=total([(p,1),(3,2)],discount=d)) is int and v==((p+6)*(100-d)+50)//100 for d in ds)
groups=[lambda:total([(125,2)])==250,lambda:good(99,[0,100]),lambda:all(good(p,range(1,100)) for p in (0,1,5,99,125)),lambda:good(10**16+1,range(101)),lambda:all(rejects(lambda:total([(1,1)],discount=d)) for d in (-1,101))]
''','''from orders import totals
s="sku,qty\\n"
x=s+' A ,2\\n\\n"a,b",3\\nA,5\\na,1\\n'
def parse(t):
 from parser import parse as p
 return p(t)
groups=[lambda:totals(s+'a,2\\na,3')=={'a':5},lambda:parse(x)==[('A',2),('a,b',3),('A',5),('a',1)],lambda:totals(x)=={'A':7,'a,b':3,'a':1},lambda:all(rejects(lambda:parse(s+r)) for r in [' ,1','a,0','a,-1','a,1.3','a,','a,abc']),lambda:all(rejects(lambda:parse(s+r)) for r in ['a','a,1,2'])]
''']
for d in sorted(root.glob('?-?')):
 if not (d/'check').exists():continue
 if not (d/'groups').exists():
  r=subprocess.run(['./trial','python3','-B','-c',code+tests[int(d.name[-1])]+'print([check(g) for g in groups])'],env=dict(os.environ,CASE=d.name),capture_output=True,text=True,timeout=30)
  (d/'groups').write_text(r.stdout or r.stderr[-200:])
 print(d.name,(d/'groups').read_text().strip())
