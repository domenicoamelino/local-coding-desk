"""Inject a repeated read only, then let live Gemma finish the synthetic task."""
if __name__=='__main__':
 import verify_e_smoke,peers_inference as pi,coordination,traffic,subprocess
 real=pi.stream
 count=0
 def repeated(s,port,p,role):
  global count,root
  root=s.project_root
  if role=='tech-lead' and count<3:
   if count==0:real(s,port,pi.gc.request(dict(messages=[dict(role='user',content='Reply ready.')])),role)
   count+=1
   out=coordination.answer('')
   out['message']['tool_calls']=[dict(function=dict(name='read',arguments=dict(path='label.js')))]
   return out
  return real(s,port,p,role)
 pi.stream=repeated
 verify_e_smoke.main()
 rows=traffic.records(root)[1]
 print([(r['role'],r['tool'],r['status'],r['label'][:36]) for r in rows])
 assert count==3
 assert 'rejected_read' in (root.parent/'engineering/decisions.jsonl').read_text('utf8')
 print('Recovery to live Gemma PASS')
