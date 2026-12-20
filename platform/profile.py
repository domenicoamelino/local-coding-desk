import json,sys
m=sys.argv[1]
def rule(a,r,e='allow'):return dict(action=a,resource=r,effect=e)
p=dict(name='Local',package='@opencode/ai/providers/openai-compatible',settings=dict(baseURL='http://127.0.0.1:11435/v1'),models={m:dict(name=m,capabilities=dict(tools=True,input=['text'],output=['text']),limit=dict(context=32768,output=3072))})
print(json.dumps(dict(model='local/'+m,small_model='local/'+m,providers=dict(local=p),policies=[rule('provider.use','*','deny'),rule('provider.use','local')],permissions=[rule('*','*','deny')]+[rule(a,'*') for a in ('read','edit','glob','grep','list','write','todowrite','apply_patch')]+[rule('shell',x) for x in ('python3 -B -m unittest -v','git status --short','git diff','ls')]),indent=2))
