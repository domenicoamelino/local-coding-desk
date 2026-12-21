import repository_plan as repo
import re, json, hmac, threading, time, http.server
import conversation as c
from contextvars import ContextVar
editor_scope=ContextVar('editor_scope',default=None)


HELP = """Describe one goal in the active workspace in SMARTINI or OpenCode. Example: Add a theme picker to index.html and remember the selection across reloads. Ask "Is this task still ongoing?" or "Do you need my input?" For a feature, review the draft, request edits and say I approve the plan for an owner link. Or use a command below.\n\n- questions\n- answer <workflow ID>: Your decision

- environment / install next dependencies / resolve next dependencies / check next / start next preview
- status
- results
- memory
- remember convention naming: Use snake_case
- retire naming
- team mixed node: Edit only index.html. Improve the heading and preserve controls. (Standalone sites use offline Chromium and require visual review.)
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
    import workflow
    for j in sorted(workflow.project(rows),key=lambda x:x['start'],reverse=True)[:5]:
        state=j['state']
        if not j.get('end') and state!='paused' and j['id']!=team.current:state='interrupted'
        base=c.base+':8445/agents/'
        wid=j['workflow_id']
        line='['+state+' · '+wid+']('+base+'#'+wid+')'
        if j['attempt_count']>1:line+=' · Attempt '+str(j['attempt_count'])+' (current ID '+j['id']+')'
        if j.get('end'):line+=' · '+str(round(j['end']-j['workflow_start']))+'s'
        names=[n['name']+' '+n['state'] for n in j.get('steps',[]) if n.get('name') in ('Tester','Reviewer') and n['state']!='queued']
        if names:line+=' · '+', '.join(names)
        files=sorted({r['file'] for n in j.get('steps',[]) for r in n.get('assignments',[]) if r.get('state')=='done' and re.fullmatch(r'[\w./-]+',r['file'])})
        if files:line+='\n\nWritten assignments: '+', '.join('`'+v+'`' for v in files)
        if state=='needs-input':line+=' · [Question inbox]('+base+'questions)'
        if (j.get('completion') or 'observed_files' in j or j.get('unverified_changes')) and j.get('end'):
            import completion_policy
            line+='\n\n'+completion_policy.summary(j)
        import decisions
        out.append(line+decisions.chat(j))
    if len(out)==1:out.append('No team runs for this workspace. [All workflows]('+c.base+':8445/agents/)')
    return '\n\n'.join(out)

def respond(text,chat=None):
    if re.fullmatch(r'watch [0-9a-f]{32}',text):
        import delivery
        return delivery.poll(text[6:])
    if text.strip().lower()=='results':return results(c.active())
    if re.fullmatch(r'(?i)(?:how (?:is|are) (?:it|things) going|(?:is )?(?:this |my |the )?(?:task|request|workflow) (?:still )?(?:running|ongoing|done)|show (?:me )?(?:my |the )?(?:latest )?(?:progress|results))\??',text.strip()):
        return results(c.active())
    if re.fullmatch(r'(?i)(?:do you (?:have any questions|need (?:my )?input)|what (?:questions|decisions) are pending)\??',text.strip()):
        return dispatch('questions',{})
    if editor_scope.get() and re.fullmatch(r'(?i)(?:please )?(?:show (?:me )?(?:the )?|review (?:the )?)?(?:diff|code changes|changed files)[.?]?',text.strip()):
        return dispatch('review',{})
    op,args=parse(text)
    if op:
        reply = dispatch(op,args)
        if chat and op in ('team','delegate','switch','clone','create') and '[Review ' in reply:
            import chat_memory as mem
            mem.save(c.STATE/'coding-drafts',chat,None)
        return reply
    if text.strip().lower() in ('help','?'):
        return HELP
    import project_manager as pm
    if re.fullmatch(r'B1_WAIT [0-9a-f]{32}', text):
        return collect(text,chat)
    import interactive_plan as ip
    with pending_lock:
        prune()
        draft = {}
        if chat:
            import chat_memory as mem
            scope = c.active()
            root, draft = mem.load(c.STATE, chat, scope)
            line = text.strip().lower()
            if line in mem.CANCEL:
                mem.save(root, chat, None)
                for key, item in list(pending.items()):
                    if item[3] == chat:
                        pending.pop(key,None)
                cancelled.update(t for t in running if owners.get(t)==chat)
                return 'Draft cleared. Existing proposals and approved work are unchanged.'
            if draft is None:
                return 'Workspace changed. I cleared the earlier draft. Please describe your goal here.'
            if any(v==chat for v in owners.values()) or any(v[3]==chat for v in pending.values()):
                return 'A reply is pending in this chat. Wait for it or type forget draft.'
            if 'steps' in draft:
                reply=ip.interact(root,chat,draft,text,dispatch)
                if reply is not None:
                    return reply
            elif ip.SHOW.fullmatch(line) or ip.APPROVE.fullmatch(line):
                return 'No editable plan here. Check existing review links or describe a feature.'
            else:
                if line in mem.SHOW:
                    if not draft:
                        return 'No unfinished request in this chat for '+scope+'.'
                    clean = re.sub(r'[^\w .,!?\n-]', ' ', draft['text'])
                    return 'Draft for **'+scope+'**\n\n    '+clean.replace('\n','\n    ')+'\n\n'+draft['question']
                if pm.BLOCK.search(text) or re.fullmatch(r'(?:yes|ok|okay|sure|no|go ahead|proceed|approved|continue)[.!?]*',line):
                    return pm.SAFE + ('\n\n'+draft['question'] if draft else '')
                previous = draft.get('text','')
                if any(line == answer.strip().lower() for answer in previous.splitlines()):
                    return 'That answer is already recorded. Use show draft to check or forget draft to start over.'
                full = previous+'\n'+text if previous else text
                if len(full)>4000:
                    return 'Draft too long. Use forget draft and send a shorter request.'
                key = draft['questions'][-1] if draft else ''
                step = mem.workspace(previous, text, key)
                if isinstance(step,str):
                    return mem.ask(root, chat, scope, draft, full, step, mem.QUESTIONS[step])
                if step:
                    action, fields = step
                    data = dict(intent=action,project=fields['project'],suite='none',missing='none')
                    result = pm.route(full,scope,data)
                    return finish(scope,result,chat,draft,full)
                text = full
    if pm.BLOCK.search(text) and "steps" not in draft:
        return pm.SAFE
    import secrets
    with pending_lock:
        prune()
        if running or len(pending) >= 8:
            return 'The local planner is busy. Please retry shortly. Nothing started.'
        token = 'B1_WAIT ' + secrets.token_hex(16)
        if not chat:
            scope = c.active()
        owners[token] = chat
        running.add(token)
        threading.Thread(target=interpret, args=(pm,token,scope,text,chat,draft), daemon=True).start()
        return token


# Only the authenticated HTTP handler collects a result and creates a proposal.
pending_lock = threading.Lock()
owners = {}
cancelled = set()
running = set()
pending = {}


def prune():
    for key in list(pending):
        if pending[key][0] <= time.monotonic():
            del pending[key]


def interpret(pm,token,scope,text,chat,draft):
    started = time.monotonic()
    result = (None, {}, 'Local interpretation unavailable. Try again later or type help. Nothing started.')
    try:
        import interactive_plan as ip
        if 'steps' in draft:
            if re.match(r'^(?:please )?(?:why|explain|what does|what is|how does)',text.strip(),re.I):
                result=(None,{},ip.explain(draft,text))
            else:
                updated=repo.plan(c,ip,scope,draft['text'],draft['suite'],draft,text)
                result=('draft_plan',updated,'')
        else:
            data, seconds = pm.classify(text, pm.MODEL)
            if data['intent']=='team' and data['missing'] in ('none','stack') and data['suite']=='none':
                if pm.web_goal(text,c.task(scope)):
                    data=dict(data,suite='node',missing='none')
            # A bare filename stem mentioned only as part of a source path is not a workspace.
            stem=re.escape(data['project'])
            if (data['intent']=='team' and stem and re.search(r'(?<![\w.-])'+stem+r'\.(?:py|tsx?|jsx?|mdx?|css|html)\b',text)
                    and not re.search(r'(?<![\w.-])'+stem+r'(?![\w.-])',text)):
                data=dict(data,project='')
            result = pm.route(text, scope, data)
            c.audit(scope, 'interpret '+pm.MODEL, f"{data['intent']} {seconds}s -> {result[0] or 'held'}")
            if chat and result[0]=='team':
                result=('draft_plan',repo.plan(c,ip,scope,text,result[1]['suite']),'')
    except repo.Changed:
        result = (None, {}, 'Workspace changed. Use forget draft and request a fresh plan.')
    except Exception:
        result = (None, {}, 'Could not produce a validated response. Any existing draft is unchanged. Try a shorter request. Nothing started.')
    finally:
        with pending_lock:
            owners.pop(token,None)
            running.discard(token)
            if token in cancelled:
                cancelled.remove(token)
            elif time.monotonic() < started + 180:
                pending[token] = (started + 180, scope, result, chat, draft, text)
                timer = threading.Timer(181, expire, args=(token,))
                timer.daemon = True
                timer.start()


def expire(token):
    with pending_lock:
        pending.pop(token, None)


def collect(token,chat=None):
    with pending_lock:
        prune()
        if token in pending and pending[token][3] != chat:
            return 'Plan unavailable in this chat.'
        if token in running and owners.get(token) != chat:
            return 'Plan unavailable in this chat.'
        if token in running:
            return token
        item = pending.pop(token, None)
    if not item:
        return 'Plan expired. Please restate the request.'
    return finish(*item[1:])


def finish(scope,result,chat,draft,text):
    op,args,plan = result
    if chat:
        import chat_memory as mem
        import project_manager as pm
        if scope != c.active():
            return 'Active workspace changed. Please restate the request.'
        root = c.STATE / 'coding-drafts'
        if op=='draft_plan':
            import interactive_plan as ip
            _, current=mem.load(c.STATE,chat,scope)
            if draft!=current:
                return 'Draft changed or expired. Please check the latest draft.'
            c.audit(scope,'interactive plan',f"v{args['version']} {len(args['steps'])} steps")
            mem.save(root,chat,args)
            return ip.render(args)
        if not op and plan.startswith(tuple(pm.ASK.values())):
            key = next(k for k,q in pm.ASK.items() if plan.startswith(q))
            if key=='project' and re.search(r'\b(create|new|blank)\b',text,re.I):
                key='name'
            return mem.ask(root, chat, scope, draft, text, key, mem.QUESTIONS.get(key) or pm.ASK[key])
    if not op:
        return plan
    try:
        reply = dispatch(op,args,scope)
    except ValueError:
        return 'Please verify the active workspace, project name and request scope. Nothing started.'
    if not plan:
        return reply
    if '[Review ' not in reply:
        return reply
    if chat and draft:
        mem.save(root, chat, None)
    return '**Proposed steps · '+scope+'**\n\n'+plan+'\n\nNothing started. Check the owner review below before approving.\n\n'+reply


def dispatch(op,args,expected=None,snapshot=None):
    if not c.mutate.acquire(timeout=3):return "Busy. Try again."
    try:
        scope=c.active()
        if editor_scope.get() and (scope!=editor_scope.get() or op=='delegate'):
            return 'Check the active workspace and describe a feature for the team.'
        if expected is not None and scope != expected:
            return 'Active workspace changed. Please restate the request.'
        if op=='results':return results(scope)
        if snapshot and c.fingerprint(scope)!=snapshot:
            return 'Repository changed. Use forget draft and request a fresh plan. Nothing started.'
        try:result=c.propose(scope,dict(tool=op,args=args),origin="OpenCode" if editor_scope.get() else "SMARTINI")
        except ValueError:
            if op=='environment' and (args.get('operation','').startswith('next-') or args.get('operation') in ('packages','preview') and (c.task(scope)/'package.json').is_file()):
                import next_profile
                return 'Request blocked. '+next_profile.describe(scope)
            if op=='answer':return 'Please review new evidence or the active project in the [Question inbox]('+c.base+':8445/agents/questions). No action taken.'
            raise
        if snapshot:
            match=re.search(r'/action/([\w-]+)',result)
            if not match or c.requests.get(match[1],{}).get('digest')!=snapshot:
                if match:c.requests.pop(match[1],None)
                return 'Snapshot mismatch. Request a fresh plan.'
        if op=='review':
            return 'Changes in '+scope+'\n\n    '+result.replace('\n','\n    ')
        if op=='questions':
            v=json.loads(result)
            return '[Question inbox]('+v['inbox']+') · '+scope+'\n\n'+('\n\n'.join(re.sub(r'[^\w .,?!-]',' ',x['question'])[:450]+'\n\n[Answer '+x['id']+']('+x['url']+')' for x in v['questions']) or 'No pending questions for this project.')
        if op=='memory':
            v=json.loads(result)
            return 'Project memory · '+v['repo']+' · revision '+str(v['version'])+'\n\n'+'\x60'*3+'json\n'+json.dumps(dict(notes=v['notes'],recent=v['history'][:3]),indent=2,ensure_ascii=False)+'\n'+'\x60'*3
        if op=="status" and json.loads(result).get('questions'):
            return "Workspace "+scope+" — team needs input. Review each question before replying.\n\n"+"\n\n".join(re.sub(r"[^\w .,?!-]", " ", x['question'])[:400]+"\n\n[Answer "+x['id']+"]("+c.base+":8445"+x['path']+")" for x in json.loads(result)['questions'])
        if op=="status":return "Workspace status\n\n```json\n"+json.dumps(json.loads(result),indent=2)+"\n```"
        if result.startswith('Pending only. Show this exact link to the owner: '):
            result=result.split('owner: ',1)[1].removesuffix(' Stop here.')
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
            fields=json.loads(raw)
            if not isinstance(fields,list) or len(fields) not in (3,4):raise ValueError()
            ts,nonce,text=fields[:3]
            chat=fields[3] if len(fields)==4 else None
            if chat is not None and not re.fullmatch('[a-f0-9]{64}',chat):raise ValueError()
            now=time.time()
            self.server.used={k:v for k,v in self.server.used.items() if v>=now}
            if abs(now-ts)>30 or nonce in self.server.used or not 1<=len(text)<=4000:raise ValueError()
            self.server.used[nonce]=now+65
        except Exception:return self.send_error(403)
        try:reply=respond(text,chat)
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

