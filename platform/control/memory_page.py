import conversation as c,project_memory as pm
from datetime import datetime,timezone
def date(t):return datetime.fromtimestamp(t,timezone.utc).strftime('%d %b %Y · %H:%M UTC')
page=c.jinja2.Environment(autoescape=True).from_string("""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>Project memory · Agent traffic</title>
<style>*{box-sizing:border-box}body{margin:0;background:#f4f6f9;color:#152637;font:15px/1.55 system-ui}header{background:#102637;color:white;padding:18px 5%}header a{color:#69edce}main{max-width:970px;margin:auto;padding:22px}section{border:1px solid #dae3ec;border-radius:14px;background:white;padding:20px;margin:18px 0}article{border-top:1px solid #dae3ec;padding:16px 0;overflow-wrap:anywhere}button,input,select{font:inherit;padding:9px;border-radius:7px;border:1px solid #bacbd8;margin:6px 6px 6px 0;max-width:100%}button{background:#155d55;color:white;cursor:pointer}article button{background:white;color:#96442a}small{color:#526a80}h1,h2,p{margin:6px 0}h2{font-size:19px}a{color:#1261a3}form{margin:0}input[name=text]{width:100%}strong{background:#ddf6ee;color:#066754;padding:4px 8px;border-radius:6px;font-size:13px}</style>
<header><a href="/agents/">← Agent traffic</a>　 /　 Project memory</header><main><small>ACTIVE WORKTREE · {{v.project}}</small><h1>{{v.repo}} <small> · revision {{v.version}}</small></h1>
<section><h2>Approved notes · {{v.notes|length}}</h2><p>Shared with local coding agents across this repository. Current instructions take priority. Notes cannot grant permissions.</p>
{% for k,n in v.notes.items() %}<article><strong>{{n.category}}</strong>　<b>{{k}}</b><p>{{n.text}}</p><small>{{n.origin}} · {{date(n.updated)}}</small>
<form method=post>{{hidden}}<input type=hidden name=key value="{{k}}"><button name=op value=retire>Review retirement</button></form></article>{% else %}<p>No approved notes yet.</p>{% endfor %}</section>
<section><h2>Save or revise a note</h2><p>Use an existing key to replace its note. Keep secrets out. Review and confirm on the next page.</p>
<form method=post>{{hidden}}<select aria-label=Category name=category>{% for category in categories %}<option>{{category}}</option>{% endfor %}</select>
<input name=key placeholder="Note key" aria-label="Note key" pattern="[a-z][a-z0-9_-]{0,31}" required><input name=text placeholder="One factual line" aria-label="Note text" maxlength=360 required><button name=op value=remember>Review note</button></form></section>
<section><h2>Worktree history</h2><p>Only the three latest outcomes are included in new sessions.</p>
{% for r in v.history %}<article><a href="/agents/#{{r.run}}">{{date(r.time)}}</a> · {{r.suite}} · <b>{{r.status}}</b>{% if r.corrected %} · correction attempted{% endif %}{% if r.blocked %}<p>Failed stages: {{r.blocked|join(', ')}}</p>{% endif %}</article>{% else %}<p>No recorded team runs yet.</p>{% endfor %}</section></main></html>""")
def render(h,body):
 s=c.active()
 if s=='pilot':return h.reply(409,'text/plain',b'Select a managed workspace')
 v=pm.view(s)
 if body is not None:
  fields=dict(c.url.parse_qsl(body.decode(),max_num_fields=7))
  if not c.hmac.compare_digest(fields.pop('csrf',''),c.csrf):return h.reply(403,'text/plain',b'Invalid form')
  if not c.mutate.acquire(timeout=3):return h.reply(409,'text/plain',b'Busy')
  try:
   if s!=c.active() or fields.pop('revision','')!=pm.view(s)['revision']:return h.reply(409,'text/plain',b'Reload memory before editing')
   op=fields.pop('op','')
   if op not in ('remember','retire'):raise ValueError('Unknown action')
   result=c.propose(s,dict(tool=op,args=fields),origin='Project memory')
   key=result.split(c.target)[1].split(')')[0]
   h.send_response(303);h.send_header('Location','/action/'+key);h.end_headers()
  except ValueError as e:return h.reply(400,'text/plain',str(e).encode())
  finally:c.mutate.release()
  return
 from markupsafe import Markup
 hidden=Markup('<input type=hidden name=csrf value="{}"><input type=hidden name=revision value="{}">').format(c.csrf,v['revision'])
 return h.reply(200,'text/html',page.render(v=v,hidden=hidden,categories=pm.CATEGORIES,date=date).encode())

