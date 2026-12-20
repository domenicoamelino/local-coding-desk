from portal import *
from urllib.error import HTTPError
s=admit()
print('UM870 audit',datetime.datetime.now().isoformat())
print(json.dumps(s,indent=2))
baseline=dict((x.split()[1],x.split()[0]) for x in (STATE/'before').read_text().splitlines())
now=dict((x.split()[1],x.split()[0]) for x in run('docker','ps','-a','--format','{{.ID}} {{.Names}}').splitlines())
assert baseline.items()<=now.items()
print('Preserved all',len(baseline),'preexisting container IDs')
for k,args in [('networks',['network','ls','--format','{{.ID}} {{.Name}}']),('volumes',['volume','ls','-q'])]:
 assert set((STATE/k).read_text().splitlines())<=set(run('docker',*args).splitlines());print('Preserved',k)
base=json.loads((STATE/'serve-before').read_text())
live=json.loads(run('tailscale','serve','status','--json'))
for k in ('TCP','Web'):
 for port,v in base[k].items():assert live[k][port]==v
assert not live.get('AllowFunnel')
print('Original routes unchanged, no Funnel')
for k,v in [('free',0),('used',90),('mode','protection'),('mode','nightly'),('mode','audio'),('allowed',False),('worker',False),('containers',[]),('ports',[]),('ingestion','active'),('load',100)]:
 assert reasons(dict(s,**{k:v})),k
print('Policy denials 11/11')
for port in [4105,4106]:
 try:urlopen('http://127.0.0.1:'+str(port),timeout=4);raise AssertionError
 except HTTPError as e:assert e.code==403
 print('Denied bare loopback',port)
print('Git history',head('demo'),head('expense-manager') or 'unborn')
assert not head('expense-manager') and not git('expense-manager','diff','--cached','--name-only')
print('No initial commit or staged files')
print('Images',IMAGES)
for k in ['node','python']:print(act(k,'expense-manager',{}))
for kind in ['api','db']:
 n=ident('expense-manager',kind)
 data=json.loads(run('docker','inspect',n))[0]
 h=data['HostConfig']
 assert h['NetworkMode']=='none' and h['ReadonlyRootfs'] and h['Memory']==2147483648 and h['PidsLimit']==192 and h['CapDrop']==['ALL']
 assert all('docker.sock' not in mount['Source'] for mount in data['Mounts'])
 print(n,'no networking, rootfs read-only, no Docker socket, all capabilities dropped, 2 GiB and 192 PID limits')
print('Preview health',page('expense-manager','/api/expenses',None)[0])
