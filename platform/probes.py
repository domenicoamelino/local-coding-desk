import urllib.request as u,json,time,sys
def api(path,data=None):
 return json.load(u.urlopen('http://127.0.0.1:11435/api/'+path,json.dumps(data).encode() if data else None,timeout=600))
def mem():return int(next(l.split()[1] for l in open('/proc/meminfo') if l.startswith('MemAvailable')))//1024
m=sys.argv[1]
print(m,mem(),api('ps'))
for i in range(3):
 n=71+i
 t=time.monotonic()
 r=api('chat',dict(model=m,stream=False,think=False,options=dict(num_ctx=32768,num_predict=100,temperature=0),messages=[dict(role='user',content=f'Use lookup to retrieve invoice {n}. Call the tool now.')],tools=[dict(type='function',function=dict(name='lookup',description='Retrieve invoice',parameters=dict(type='object',properties=dict(id=dict(type='integer')),required=['id'])))]))
 print(dict(wall=time.monotonic()-t,load=r['load_duration']/1e9,prompt=r['prompt_eval_count'],pps=r['prompt_eval_count']*1e9/max(1,r['prompt_eval_duration']),tokens=r['eval_count'],tps=r['eval_count']*1e9/r['eval_duration'],calls=r['message'].get('tool_calls'),available=mem()))
 print(api('ps'))
