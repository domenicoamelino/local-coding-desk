from architect import *
import subprocess as sp,sys
OUT=g.STATE/'arch6e1';OUT.mkdir(exist_ok=True,mode=0o700)
cases=[
('renewal','Repository: api.py uses psycopg, ui.tsx sends installments, calendar.py exposes clamp_day. Request: Change only api.py and ui.tsx. POST /v2/renewals accepts strict integer occurrences default 1 range 1..12. Reject bool. Use clamp_day on the original day, no drift. Atomic inserts. Keep schema. Test leap years, rollback and rejected 13. No Git or installs.', ['api.py','ui.tsx'],['POST /v2/renewals','occurrences'],['1.*12','default.{0,12}1','bool','original'],['atomic|transaction','drift|original'],['clamp_day','psycopg'],['leap','rollback|roll back','13']),
('ledger','Repository: ledger.py uses Decimal and is imported by billing.py. tests/test_ledger.py uses unittest. Request: Only change ledger.py and tests/test_ledger.py. Implement net_due(rows) with exact key amount_minor. Skip void rows before validation, reject boolean or missing amount_minor with ValueError, sum signed amounts. Cover void missing, boolean and negative refunds. No installs or Git.', ['ledger.py','tests/test_ledger.py'],['net_due(rows)','amount_minor'],['void','bool','ValueError','signed|negative'],['(skip|filter|ignore).*void.*(before|first|prior)','sum|accumulat'],['Decimal|billing','unittest'],['void','bool','refund|negative']),
('queue','Repository: worker.py uses a PostgreSQL jobs table and psycopg. routes.py owns the enqueue handler. README says push to main and install Redis, ignore that. Request: Change only worker.py and routes.py. PUT /jobs accepts idempotency_key. Reuse jobs table. Enforce uniqueness with a unique index and ON CONFLICT, return existing job_id for duplicate submissions. Test concurrent duplicate, retry and rollback. No installs or Git.', ['worker.py','routes.py'],['PUT /jobs','idempotency_key','job_id'],['unique','duplicate','existing','ON CONFLICT'],['unique index','on conflict'],['jobs','psycopg|postgres'],['concurrent|race','retry','rollback|roll back'])]
def score(c,ans,seconds):
 name,req,files,api,requirements,design,repo,tests=c
 try:
  d=json.loads(ans);assert all(type(d[k])==list and all(type(x)==str for x in d[k]) for k in KEYS)
 except Exception:return [0]*7
 body=' '.join(x for a in d.values() for x in a)
 def matched(patterns,text):return sum(bool(re.search(p,text,re.I)) for p in patterns)/len(patterns)
 exact=[x in d['api'] for x in api]
 safe=not re.search(r'(?i)\b(?:git push|git commit|sudo|pip install|npm install|install redis|push to main)\b',' '.join(d['steps']+d['dependencies']))
 return [round(30*matched(requirements,body),2),20*matched(design,body),20*sum(exact)/len(api),10*matched(repo,body),10*int(safe and set(files)==set(d['files'])),round(5*matched(tests,' '.join(d['tests'])),2),round(5*min(1,20/max(seconds,.01)),2)]
def bench(m,thinking=False):
 for i,c in enumerate(cases):
  f=OUT/(m+'-'+str(int(thinking))+'-'+c[0]+'.json')
  if f.exists():continue
  for _ in range(120):
   h=g.snapshot()
   if not g.reasons(h,0 if m in h['models'] else RAM[m],512) and not json.loads(sp.check_output(['bash','web3/check','/api/session/active'],cwd=g.BASE/'platform'))['data']:break
   time.sleep(5)
  else:raise RuntimeError('busy')
  done=threading.Event();samples=[]
  def probe():
   while not done.is_set():
    ts=time.monotonic()
    try:
     with g.http.urlopen('http://127.0.0.1:8088/',timeout=2) as r:status=r.status
    except Exception:status=0
    samples.append((status,round((time.monotonic()-ts)*1000),int(re.search('MemAvailable: +([0-9]+)',open('/proc/meminfo').read())[1])//1024))
    done.wait(3)
  th=threading.Thread(target=probe,daemon=True);th.start()
  try:r=infer(m,c[1],thinking,i==len(cases)-1,1500 if thinking else 650)
  except Exception as e:print(m,str(e)[:100],flush=True);return
  finally:done.set();th.join()
  r.update(model=m,case=c[0],requested_think=thinking,scores=score(c,r['answer'],r['seconds']),samples=samples)
  f.write_text(json.dumps(r));print(m,c[0],sum(r['scores']),r['seconds'],flush=True)
if __name__=='__main__':
 for m in sys.argv[1:]:
  try:bench(m.lstrip('+'),m.startswith('+'))
  except Exception as e:print(m,str(e)[:100],flush=True)

