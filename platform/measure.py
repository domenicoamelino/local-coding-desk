import ast,json,pathlib,statistics,subprocess
root=pathlib.Path('../benchmarks/b')
for i in range(6):
 f=root/f'{i}.log'
 if not f.exists():continue
 rows=[ast.literal_eval(x) for x in f.read_text().splitlines() if x.startswith("{'wall'")]
 if len(rows)<3:print(i,'incomplete',f.read_text()[-90:]);continue
 print(i,f.read_text().split()[0],round(rows[0]['load'],1),*[round(statistics.median(r[k] for r in rows),2) for k in ('pps','tps')],sum([c['function']['name']=='lookup' and c['function']['arguments']=={'id':71+j} for c in r['calls'] or []]==[True] for j,r in enumerate(rows)))
 for j in range(2):
  d=root/f'{i}-{j}'
  if not (d/'events').exists():continue
  ev=[]
  for l in (d/'events').read_text().splitlines():
   try:ev.append(json.loads(l))
   except:pass
  tools=[e['part'] for e in ev if e['type']=='tool_use']
  print(j,'tools',len(tools),'errors',sum(p['state']['status']!='completed' for p in tools),'retry',sum(e['type']=='retry' for e in ev),'shell',[('OK' if 'OK' in s else 'FAIL' if 'FAILED' in s else '?') for p in tools if p['tool']=='shell' for s in [str(p['state'].get('output'))]],end=' ')
  if (d/'result').exists():
   rc,t,models=json.loads((d/'result').read_text())
   print(rc,round(t),[(round(m['size']/2**30,2),m['context_length']) for m in models],(d/'check').read_text().splitlines()[-2:] if (d/'check').exists() else [])
  else:print('running')
