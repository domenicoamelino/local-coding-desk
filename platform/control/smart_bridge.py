import re, json, hmac, threading, time, http.server
import conversation as c

HELP = """Use one request at a time.\n\n- questions\n- answer <workflow ID>: Your decision

- environment / install next dependencies / resolve next dependencies / check next / start next preview
- status
- results
- memory
- remember convention naming: Use snake_case
- retire naming
- team mixed node: Coordinated append. Edit only money.ts, money.test.ts. Add a formatter with tests.
- team: Implement double(n) in calc.py and add test_calc.py\n- For independent checks, specify a single standalone function and file. Other team runs need manual review.
- All new team plans require an independent review before edits. Optional separate lines: Plan files: a.py, test_a.py / Plan fields: order_id / Plan terms: rollback\n- team adaptive unittest: Enable bounded local escalation\n- team gemma unittest: Use Gemma for every role
- create project recipe-book
- switch to recipe-book
- clone https://github.com/owner/repository as recipe-book
- start database / install dependencies / start preview / stop environment
- code: Write a Python calculator and unit tests
- request commit: Message | file.py
- request push

Review each change on the owner approval page. For coding, verify the active project before approval."""
def parse(text):
    text = re.sub(r"(?i)^please +","",text.strip())
    if text.lower() in ('questions','inbox','pending questions'):return 'questions',{}
    m=re.fullmatch(r'answer ([a-f0-9]{20}): +(.+)',text,re.S)
    if m:return 'answer',dict(id=m[1],answer=m[2])
    if re.fullmatch(r"(status|workspace status|what project is active[?]?)",text,re.I):
        return "status",{}
    for pattern,op in [(r"create (?:a )?(?:new )?(?:local )?project (?:called )?([a-z0-9-]+)","create"),(r"switch to ([a-z0-9-]+)","switch")]:
        m=re.fullmatch(pattern,text,re.I)
        if m:return op,dict(project=m[1])
    m=re.fullmatch(r"clone (https://github.com/[^ ]+) as ([a-z0-9-]+)",text)
    if m:return "clone",dict(url=m[1],project=m[2])
    if text.lower()=='environment':return 'profile',{}
    env={"install next dependencies":"next-install","resolve next dependencies":"next-resolve","check next":"next-check","start next preview":"next-preview","start database":"db","install dependencies":"packages","start preview":"preview","stop environment":"stop"}
    if text.lower() in env:return "environment",dict(operation=env[text.lower()])
    if text.lower()=="request push":return "git_request",dict(operation="push")
    m=re.fullmatch(r"request commit: (.+?) *[|] *(.+)",text)
    if m:return "git_request",dict(operation="commit",message=m[1],files=m[2])
    m=re.fullmatch(r"(pause|resume) ([a-f0-9]{20})",text)
    if m:return m[1],dict(id=m[2])
    m=re.fullmatch(r"team checkpoint (mixed|gemma|adaptive) (unittest|python|node): +(.+)",text,re.S)
    if m:return "team",dict(prompt=m[3],profile=m[1],suite=m[2],checkpoint="yes")
    m=re.fullmatch(r"team(?: (mixed|gemma|adaptive))?(?: (unittest|python|node))?: +(.+)",text,re.S)
    if m:return "team",dict(prompt=m[3],profile=m[1] or "mixed",suite=m[2] or "unittest")
    if text.lower()=='memory':return 'memory',{}
    m=re.fullmatch(r'remember (requirement|decision|convention|defect|todo|environment) ([a-z][a-z0-9_-]{0,31}): +(.+)',text)
    if m:return 'remember',dict(category=m[1],key=m[2],text=m[3])
    m=re.fullmatch(r'retire ([a-z][a-z0-9_-]{0,31})',text)
    if m:return 'retire',dict(key=m[1])
    if text.startswith("code: ") and text[6:].strip():return "delegate",dict(prompt=text[6:])
    return None,{}
def results(scope):
    import team
    rows=[]
    for f in team.root.glob('*.json'):
        if not re.fullmatch('[a-f0-9]{20}',f.stem) or f.is_symlink():continue
        j=json.loads(f.read_text())
        if j.get('project')!=scope or j.get('id')!=f.stem:continue
        rows.append(j)
    out=['**Team results · '+scope+'**']
    for j in sorted(rows,key=lambda x:x['start'],reverse=True)[:5]:
        state=j['state']
        if not j.get('end') and state!='paused' and j['id']!=team.current:state='interrupted'
        base=c.base+':8445/agents/'
        line='['+state+' · '+j['id']+']('+base+'#'+j['id']+')'
        if j.get('end'):line+=' · '+str(round(j['end']-j['start']))+'s'
        names=[n['name']+' '+n['state'] for n in j.get('steps',[]) if n.get('name') in ('Tester','Reviewer') and n['state']!='queued']
        if names:line+=' · '+', '.join(names)
        files=sorted({r['file'] for n in j.get('steps',[]) for r in n.get('assignments',[]) if r.get('state')=='done' and re.fullmatch(r'[\w./-]+',r['file'])})
        if files:line+='\n\nWritten assignments: '+', '.join('`'+v+'`' for v in files)
        if state=='needs-input':line+=' · [Question inbox]('+base+'questions)'
        out.append(line)
    if len(out)==1:out.append('No team runs for this workspace. [All workflows]('+c.base+':8445/agents/)')
    return '\n\n'.join(out)

def respond(text):
    if re.fullmatch(r'watch [0-9a-f]{32}',text):
        import delivery
        return delivery.poll(text[6:])
    if text.strip().lower()=='results':return results(c.active())
    op,args=parse(text)
    if not op:return HELP
    if not c.mutate.acquire(timeout=3):return "Busy. Try again."
    try:
        scope=c.active()
        try:result=c.propose(scope,dict(tool=op,args=args),origin="SMARTINI")
        except ValueError:
            if op=='environment' and (args.get('operation','').startswith('next-') or args.get('operation') in ('packages','preview') and (c.task(scope)/'package.json').is_file()):
                import next_profile
                return 'Request blocked. '+next_profile.describe(scope)
            if op=='answer':return 'Please review new evidence or the active project in the [Question inbox]('+c.base+':8445/agents/questions). No action taken.'
            raise
        if op=='questions':
            v=json.loads(result)
            return '[Question inbox]('+v['inbox']+') · '+scope+'\n\n'+('\n\n'.join(re.sub(r'[^\w .,?!-]',' ',x['question'])[:450]+'\n\n[Answer '+x['id']+']('+x['url']+')' for x in v['questions']) or 'No pending questions for this project.')
        if op=='memory':
            v=json.loads(result)
            return 'Project memory · '+v['repo']+' · revision '+str(v['version'])+'\n\n'+'\x60'*3+'json\n'+json.dumps(dict(notes=v['notes'],recent=v['history'][:3]),indent=2,ensure_ascii=False)+'\n'+'\x60'*3
        if op=="status" and json.loads(result).get('questions'):
            return "Workspace "+scope+" — team needs input. Review each question before replying.\n\n"+"\n\n".join(re.sub(r"[^\w .,?!-]", " ", x['question'])[:400]+"\n\n[Answer "+x['id']+"]("+c.base+":8445"+x['path']+")" for x in json.loads(result)['questions'])
        if op=="status":return "Workspace status\n\n```json\n"+json.dumps(json.loads(result),indent=2)+"\n```"
        return "Active workspace: `"+scope+"`\n\n"+result
    finally:c.mutate.release()

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        try:
            self.connection.settimeout(4)
            n=int(self.headers["Content-Length"])
            if self.path!="/proposal" or not 1<=n<=26000:raise ValueError()
            raw=self.rfile.read(n)
            if not hmac.compare_digest(self.headers.get("X-Signature",""),hmac.digest(self.server.key,raw,"sha256").hex()):raise ValueError()
            ts,nonce,text=json.loads(raw)
            now=time.time()
            self.server.used={k:v for k,v in self.server.used.items() if v>=now}
            if abs(now-ts)>30 or nonce in self.server.used or not 1<=len(text)<=4000:raise ValueError()
            self.server.used[nonce]=now+65
        except Exception:return self.send_error(403)
        try:reply=respond(text)
        except Exception:reply="Request blocked or unavailable. Check workspace status and project name."
        data=json.dumps(dict(reply=reply)).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)
def start():
    key=(c.STATE/"smartini.key").read_bytes()
    if len(key)!=32:raise ValueError("Invalid key")
    srv=http.server.HTTPServer(("127.0.0.1",14197),Handler)
    srv.key=key
    srv.used={}
    threading.Thread(target=srv.serve_forever,daemon=True).start()

