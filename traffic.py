"""Read-only, session-bound loopback timeline for OpenCode Peers."""
import http.server,threading,sqlite3,json,time,secrets,os,html
from pathlib import Path
from recovery import DB
from collections import deque

def records(project,db=DB):
    if not db.is_file():return [],[]
    c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True,timeout=.5)
    try:
        path=project.resolve().as_posix()
        agents=c.execute('select id,parent_id,time_busy,time_idle,idle_outcome from session_v2 where directory=? collate nocase order by time_created',(path,)).fetchall()
        source=c.execute("""select p.session_id,p.data,s.parent_id,p.rowid,p.time_created from session_part p join session_v2 s on s.id=p.session_id
        where s.directory=? collate nocase and p.type in ('tool','text') order by p.rowid desc limit 400""",(path,)).fetchall()
    finally:c.close()
    events=[]
    for sid,raw,parent,key,created in reversed(source):
        p=json.loads(raw);st=p.get('state',{});name=p.get('name','report')
        a=st.get('input') or {};meta=st.get('metadata') or {}
        status=st.get('status','message')
        stamp=p.get('time') or {}
        ts=stamp.get('completed') or stamp.get('created') or stamp.get('start') or created
        if name=='report':
            detail=p.get('text','').strip()
            if detail in ('','thought'):continue
            label=detail.splitlines()[0][:130]
        else:
            label=str(a.get('description') or a.get('path') or a.get('pattern') or a.get('command') or name)
            if name=='read' and 'offset' in a:label+=' · line '+str(a['offset'])+' · '+str(a.get('limit','default'))+' lines'
            if name=='shell' and meta.get('exit') is not None:
                label+=' · exit '+str(meta['exit'])
                if meta['exit']!=0:status='failed'
            detail=str(a.get('prompt') or label)
            if st.get('error'):detail+='\n'+str(st['error'])[:280]
            if name=='subagent' and meta.get('sessionID'):detail+='\nDeveloper session '+meta['sessionID'][-8:]
        start=stamp.get('start') or stamp.get('created') or created
        end=stamp.get('completed') or stamp.get('end')
        elapsed=max(0,end-start) if end else None
        events.append(dict(elapsed=elapsed,id=key,ts=ts,role='Developer' if parent else 'Tech Lead',sid=sid[-8:],tool=name,status=status,label=label[:170],detail=detail[:2200]))
    return agents,events

class Traffic:
    def __init__(self,project,watch,folder):
        self.project=project;self.watch=watch;watch.traffic=self
        self.mode='Folder edits' if folder else 'Edit review'
        self.count=0;self.extra=deque(maxlen=150);self.active=None;self.tick=0
        self.stop=threading.Event();self.data={};self.token=secrets.token_urlsafe(24)
        self.page=Path(__file__).with_name('traffic.html').read_text('utf-8-sig')
    def generating(self,role,n):
        self.active=(role,n,time.time()) if role else None
    def notice(self,label,detail):
        now=int(time.time()*1000)
        self.extra.append(dict(ts=now,id='n'+str(time.time_ns()),role='Control',sid='',tool='signal',label=label,status='notice',detail=detail[:1600]))
    def update(self,closed=False):
        now=time.time();active=self.active
        try:agents,events=records(self.project)
        except (sqlite3.Error,ValueError,TypeError):
            if self.data:self.data=dict(self.data,status='Log temporarily unavailable',beat=now)
            return
        busy=[x for x in agents if x[2] and (not x[3] or x[2]>x[3])]
        pending=[e for e in events if e['status'] in ('pending','running') and any(x[0].endswith(e['sid']) for x in busy)]
        last=events[-1] if events else {}
        if closed:status='Session ended'
        elif active:
            status=active[0]+' · '+('No recent output' if active[1] and now-active[2]>self.watch.limits['quiet_seconds'] else ('Generating' if active[1] else 'Loading / processing'))
        elif pending:
            op=pending[-1]
            status=op['role']+' · '+('Check OpenCode for approval or execution' if op['tool'] in ('edit','write','shell','question') else op['tool'])
        elif busy:status=('Developer' if busy[-1][1] else 'Tech Lead')+' · Session busy'
        elif last.get('tool')=='report' and 'waiting for developer' in last.get('detail','').lower():status='Idle · no active Developer'
        elif agents:status='Idle · check latest report'
        else:status='Ready for request'
        bridge=getattr(self,'bridge',None)
        monitor={} if not bridge else dict(bridge.status,hold=bridge.hold,dead=bridge.dead,blocks=self.watch.blocks)
        journal=getattr(self,'journal',None)
        proof={}
        if journal:
            proof=dict(changes=journal.diffs,failures=journal.inspect('failures'),commands=journal.inspect('commands'),permissions=journal.checks if not journal.grants else dict(session=journal.grants.describe(),review_patterns=journal.checks))
            by_id={row['id']:row for row in journal.rows}
            for event in events:
                if event['id'] in by_id:
                    event['detail']+='\n\n'+json.dumps(by_id[event['id']],ensure_ascii=False,indent=2)
                if event['elapsed'] is not None:event['detail']+='\nDuration '+str(round(event['elapsed']/1000,2))+' s'
        self.data=dict(workflow=self.workflow.snapshot() if hasattr(self,'workflow') else None,evidence=proof,supervisor=monitor,session=self.project.parent.name,mode=self.mode,beat=now,period=self.watch.limits['heartbeat_seconds'],status=status,closed=closed,reads=self.count,
          chunks=active[1] if active else 0,active=active[0] if active else '',busy=[x[0][-8:] for x in busy] if not closed else [],
          events=sorted(events+list(self.extra),key=lambda e:e['ts']))
    def start(self):
        monitor=self
        class View(http.server.BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_POST(self):
                host=f'127.0.0.1:{self.server.server_port}'
                if (self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or
                    self.headers.get('X-Peers')!='control' or self.path!='/'+monitor.token+'/control'):
                    return self.send_error(403)
                try:
                    n=int(self.headers.get('Content-Length','0'))
                    if not 0<n<=8192:raise ValueError()
                    body=json.loads(self.rfile.read(n))
                    if not isinstance(body,dict):raise ValueError()
                    bridge=getattr(monitor,'bridge',None)
                    if body.get('action') in ('guide','retry','delegate','fresh','accept'):
                        if not hasattr(monitor,'workflow') or not monitor.workflow.command(body):return self.send_error(409)
                    elif not bridge or body.get('active')!=bridge.status.get('active') or not bridge.control(body.get('action'),body.get('developer')):return self.send_error(409)
                except (ValueError,TypeError):return self.send_error(400)
                self.send_response(204);self.end_headers()
            def do_GET(self):
                if self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}':return self.send_error(403)
                if self.path=='/'+monitor.token+'/':
                    body=monitor.page;kind='text/html'
                elif self.path=='/'+monitor.token+'/state':
                    body=json.dumps(monitor.data);kind='application/json'
                else:return self.send_error(404)
                raw=body.encode()
                self.send_response(200)
                self.send_header('Content-Type',kind+'; charset=utf-8')
                self.send_header('Content-Length',str(len(raw)))
                self.send_header('Cache-Control','no-store')
                self.send_header('Referrer-Policy','no-referrer')
                self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
                self.end_headers();self.wfile.write(raw)
        self.server=http.server.ThreadingHTTPServer(('127.0.0.1',0),View)
        self.url=f'http://127.0.0.1:{self.server.server_port}/{self.token}/'
        self.update()
        def pulse():
            while not self.stop.wait(2):
                self.update()
                if time.time()-self.tick>=self.watch.limits['heartbeat_seconds']:
                    self.tick=time.time()
                    self.watch.log.log('heartbeat',state=self.data.get('status','unknown'),overlap=self.count,chunks=self.data.get('chunks',0))
        self.worker=threading.Thread(target=pulse,daemon=True);self.worker.start()
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
        print('Agent Traffic',self.url,flush=True)
        return self.url
    def close(self):
        self.stop.set();self.worker.join(3);self.server.shutdown();self.server.server_close()
        self.update(True)
        export(self.project,self.page,self.data)

def export(project,page,data):
    target=project.parent/'Agent Traffic.html'
    target.write_text(page.replace('const archive=null;', 'const archive='+json.dumps(data).replace('<',r'\u003c')+';'),encoding='utf8')
    print('Agent Traffic snapshot',target,flush=True)

