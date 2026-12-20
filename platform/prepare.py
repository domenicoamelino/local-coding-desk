import json,sys,urllib.request
model=sys.argv[1]
if model not in ('qwen3.5:9b-q8_0','qwen3.5:27b-q4_K_M'):
 raise SystemExit('Choose one of the two measured local models')
def api(path,payload=None):
 with urllib.request.urlopen('http://127.0.0.1:11435/api/'+path,json.dumps(payload).encode() if payload else None,timeout=300) as result:
  return json.load(result)
def ready():
 return any(m['name']==model and m['context_length']==32768 for m in api('ps')['models'])
if not ready():
 api('chat',dict(model=model,messages=[dict(role='user',content='Reply OK')],stream=False,think=False,options=dict(num_ctx=32768,num_predict=3)))
if not ready():raise SystemExit('32K allocation not confirmed')
print('Confirmed',model,'32768 tokens',file=sys.stderr)
