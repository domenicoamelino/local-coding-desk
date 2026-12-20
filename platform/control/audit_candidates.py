from bench_plan_gate import *
jobs=[]
for f in sorted(OUT.glob('contract-*.json')):
 r=json.loads(f.read_text())
 dest=OUT/('decision-'+f.name)
 if dest.exists() or r['errors'] or r['model']==a.es.G:continue
 c=next(x for x in cases if x[0]==r['case'])
 repo,req=c[1].split('Request: ')
 packet=a.packet_for(req,'',repo,dict(files=c[2],api=c[3],terms=[]))
 jobs.append((dest,packet,json.loads(r['answer'])))
for i,(dest,packet,answer) in enumerate(jobs):
 ready()
 v=a.verify(a.es.G,packet,answer,lambda *args,**kw:a.infer(*args,last=i==len(jobs)-1,**kw))
 dest.write_text(json.dumps(v))
 print(dest.stem,v['verdict'],v['reason'][:100],flush=True)
