import tempfile,sqlite3,traffic,json
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'mock.db'
 with sqlite3.connect(f) as c:
  c.executescript("""create table session_v2(id,title,time_busy,time_idle,time_updated);
 create table session_message(id,session_id,type,time_created,data,seq);
 create table session_part(message_id,type,data,ordinal);
 create table session_inbox(id,session_id,time_created);
 insert into session_v2 values('s','Test',1000,null,2000);
 insert into session_inbox values('q','s',2000);
 insert into session_message values('m','s','user',1000,'{"text":"example token=hidden"}',1);
 insert into session_message values('a','s','assistant',1300,'{"time":{}}',2);""")
  c.commit()
  jobs=traffic.read(f,'demo',{})
  assert [j['state'] for j in jobs]==['in-progress','queued']
  assert 'hidden' not in str(jobs)
  c.execute("insert into session_message values('i','s','idle',1900,?,3)",(json.dumps({'outcome':'succeeded'}),))
  c.commit()
  assert traffic.read(f,'demo',{})[0]['state']=='done'
  c.execute("update session_message set data=? where id='m'",(json.dumps({'text':'Finish the refactoring'}),))
  c.commit()
  assert traffic.read(f,'demo',{})[0]['state']=='review'
  for index,status in enumerate(['error','error','error','completed']):
   c.execute("insert into session_part values('a','tool',?,?)",(json.dumps(dict(name='edit',state=dict(status=status))),index))
   c.commit()
   row=traffic.read(f,'demo',{})[0]
   assert row['state']==('failed' if index<3 else 'review')
   assert 'independent verification' in row['outcome']
print('PASS queued, in-progress, done history and token masking')
