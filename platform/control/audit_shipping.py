from bench_plan_gate import a,ready,OUT,time,json
request='Change only rates.py. Implement shipping(cents) returning zero for orders of 5000 cents or more and 450 otherwise. Reject negative totals with ValueError.'
c=a.contract(request,None,['shipping(cents)'])
packet=a.packet_for(request,'',{},c)
d=dict.fromkeys(a.KEYS,[])
d.update(requirements=[request],api=c['api'],files=c['files'],tests=['Check -1, 4999, 5000, 5001'])
cases=[('correct','Raise ValueError for negatives. Return 0 if cents >= 5000 else 450.','PASS'),('threshold','Raise ValueError for negatives. Return 0 if cents > 5000 else 450.','FIX'),('negative','Clamp negative orders to zero. Return 0 if cents >= 5000 else 450.','FIX')]
for i,(tag,step,expected) in enumerate(cases):
 ready()
 start=time.time()
 v=a.verify(a.es.G,packet,dict(d,steps=[step]),lambda *args,**kw:a.infer(*args,last=i==2,**kw))
 v.update(case=tag,model=a.es.G,expected=expected,seconds=round(time.time()-start,2))
 (OUT/('shipping-'+tag+'.json')).write_text(json.dumps(v))
 print(tag,v,flush=True)
