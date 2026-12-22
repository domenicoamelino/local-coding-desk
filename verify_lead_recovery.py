"""Run a two-file synthetic smoke check with one injected Lead timeout."""
if __name__=='__main__':
 import verify_e_smoke,peers_inference as pi
 actual=pi.stream
 injected=[]
 def once(server,port,p,role):
  if role=='tech-lead' and not injected:
   injected.append(True)
   raise TimeoutError('synthetic lead timeout')
  return actual(server,port,p,role)
 pi.stream=once
 verify_e_smoke.main()
 assert injected
 print('Lead recovery smoke PASS')
