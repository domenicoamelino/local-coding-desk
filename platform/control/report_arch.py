from bench_arch import OUT,json
from statistics import mean,median
from collections import defaultdict
groups=defaultdict(list)
checks=[]
for f in sorted(OUT.glob('*.json')):
 r=json.loads(f.read_text())
 if 'scores' not in r:continue
 groups[f.stem.rsplit('-',1)[0]].append(r)
 checks.extend(r.get('samples',[]))
print('Model | Cases | Mean score | Median seconds | Structured checks passed')
print('---|---:|---:|---:|---:')
for k,ss in sorted(groups.items()):
 print(k,len(ss),round(mean(sum(r['scores']) for r in ss),2),round(median(r['seconds'] for r in ss),1),sum(not r.get('errors') for r in ss) if k.startswith('contract') else '-',sep=' | ')
if checks:print('\nHTTP 200 samples',sum(c[0]==200 for c in checks),'of',len(checks),'minimum available MiB',min(c[2] for c in checks))
