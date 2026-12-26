"""Launcher-side device worker. Never accepts laptop paths from the server."""
import http.client
import threading
from contextlib import contextmanager
import json
from pathlib import Path
import os
import secrets
import socket
import time
import syncfiles as sf


def picker():
    import tkinter as tk
    from tkinter import filedialog,messagebox
    ui=tk.Tk()
    ui.withdraw()
    ui.attributes('-topmost',True)
    try:
        folder=filedialog.askdirectory(parent=ui,title='Select or create your project folder',mustexist=False)
        if not folder:return
        root=Path(folder)
        if not root.is_dir():raise ValueError('Create the folder first')
        files,omitted=sf.scan(root)
        summary=f'{root}\n\nSend {len(files)} source files ({sum(map(len,files.values())):,} bytes) to your configured server?\nSkipped {len(omitted)} entries. Check the folder for private data first.\n\n'+', '.join(sorted(files)[:14])
        if messagebox.askyesno('Pair this folder with Local Coding Desk',summary,parent=ui):
            trusted=messagebox.askyesno('Browser isolation','Is this an empty or trusted synthetic demo? Choose No for real or unfamiliar projects. Only trusted samples may opt into the offline browser container fallback.',default='no',parent=ui)
            return root.resolve(),files,trusted
    finally:ui.destroy()


def confirm_refresh(root,files,old):
    import tkinter as tk
    from tkinter import messagebox
    ui=tk.Tk()
    ui.withdraw()
    try:
        now=sf.manifest(files)
        changed=sorted(n for n in set(now)|set(old) if now.get(n)!=old.get(n))
        ui.attributes('-topmost',True)
        return messagebox.askyesno('Refresh project snapshot',
            f'{root}\nUpload {len(files)} source files to Desk? {len(changed)} changed since the selected version.\n'+
            ', '.join(changed[:12])+'\nExisting runs are preserved. No files will be overwritten here.',parent=ui)
    finally:ui.destroy()


class Client:
    def __init__(self,home,origin=None):
        self.origin=origin or 'http://127.0.0.1:18746'
        self.remote=bool(origin)
        if self.remote:
            import re
            if not re.fullmatch(r'https://[a-z0-9.-]+\.ts\.net:[0-9]{1,5}',origin):raise ValueError('Invalid tailnet server')
        self.home=home
        home.mkdir(parents=True,exist_ok=True,mode=0o700)
        key=home/'device'
        if not key.exists():sf.atomic(key,secrets.token_hex(32).encode())
        self.secret=key.read_text().strip()
        self.device=sf.digest(self.secret.encode())
        self.last_error=''
        self.path_reply={}

    @contextmanager
    def waiting(self,kind,interval=4):
        # A separate connection reports presence only. Never poll for work here.
        done=threading.Event()
        def pulse():
            while not done.is_set():
                try:
                    self.send('heartbeat',pending=kind)
                    sf.save(self.home/'companion-status.json',dict(pid=os.getpid(),state='approval',pending=kind,time=time.time()))
                except Exception:
                    pass  # A transient outage must not answer or dismiss the dialog.
                if done.wait(interval):return
        thread=threading.Thread(target=pulse,daemon=True)
        thread.start()
        try:yield
        finally:
            done.set()
            thread.join()
            try:
                self.send('heartbeat',pending='')
                sf.save(self.home/'companion-status.json',dict(pid=os.getpid(),state='connected',time=time.time()))
            except Exception:pass

    def send(self,op,**kw):
        timeout=4 if op=='heartbeat' else 30
        conn=http.client.HTTPSConnection(self.origin[8:],timeout=timeout) if self.remote else http.client.HTTPConnection('127.0.0.1',18746,timeout=timeout)
        try:
            conn.request('POST','/device',json.dumps(dict(op=op,secret=self.secret,**kw)).encode(),
                         {'Content-Type':'application/json','Origin':self.origin})
            res=conn.getresponse()
            if res.status!=200:raise ConnectionError('Desk unavailable')
            return json.loads(res.read(13000000))
        finally:conn.close()

    def binding(self,record):
        import hmac
        data=[os.path.normcase(record['root']),record['identity']]
        return hmac.digest(self.secret.encode(),json.dumps(data).encode(),'sha256').hex()

    def record(self,sid):
        if not sf.ID.fullmatch(sid):raise ValueError('Bad workspace')
        return json.loads((self.home/(sid+'.json')).read_bytes())

    def refresh(self,request):
        record=self.record(request['sid'])
        root=Path(record['root'])
        if request.get('replace'):
            with self.waiting('replace'):picked=picker()
            if not picked:raise ValueError('Folder change cancelled')
            return self.stage(*picked,request=request)
        st=root.stat()
        if [st.st_dev,st.st_ino]!=record['identity']:raise ValueError('Original folder replaced. Choose a new folder explicitly.')
        files,_=sf.scan(root)
        with self.waiting('refresh'):
            if not confirm_refresh(root,files,record.get('delivered',record['base'])):
                raise ValueError('Snapshot cancelled')
        return self.stage(root,files,record['trusted'],request=request)

    def stage(self,root,files,trusted=False,request=None):
        sid=secrets.token_hex(6)
        if root==self.home or root in self.home.parents or self.home in root.parents:
            raise ValueError('Choose a dedicated folder')
        st=root.stat()
        record=dict(root=str(root),base=sf.manifest(files),identity=[st.st_dev,st.st_ino],trusted=trusted)
        sf.save(self.home/(sid+'.json'),record)
        payload=dict(sid=sid,label=root.name,files=sf.pack(files),trusted=trusted,binding=self.binding(record),request=request)
        sf.save(self.home/'sending.json',payload)
        self.upload()
        return sid

    def upload(self):
        p=self.home/'sending.json'
        result=self.send('upload',**json.loads(p.read_bytes()))
        if result.get('error'):raise ValueError(result['error'])
        p.unlink()

    def deliver(self,sid,job=None):
        if not sf.ID.fullmatch(sid):raise ValueError('Bad workspace')
        try:record=self.record(sid)
        except FileNotFoundError:
            source=self.send('origin',sid=sid)
            parent=self.record(source['sid'])
            if parent.get('delivered',parent['base'])!=source['base']:raise ValueError('Offline base changed')
            record=dict(root=parent['root'],identity=parent['identity'],trusted=False,base=source['base'])
            sf.save(self.home/(sid+'.json'),record)
        root=Path(record['root'])
        if [root.stat().st_dev,root.stat().st_ino]!=record['identity']:
            raise ValueError('Original directory replaced')
        if job and not sf.ID.fullmatch(job):raise ValueError('Invalid checkpoint')
        data=self.send('step_download',sid=sid,job=job) if job else self.send('download',sid=sid)
        files=sf.unpack(data['files'])
        if data['base']!=record.get('delivered',record['base']) and not (
            record.get('receipt')==[job,data['base'],data['after']]):raise ValueError('Unexpected checkpoint')
        if data['after']!=sf.manifest(files):raise ValueError('Wrong snapshot')
        archive=self.home/'backups'/sid/(job or 'accepted')
        sf.apply(root,data['base'],files,archive)
        record.update(delivered=data['after'],receipt=[job,data['base'],data['after']])
        sf.save(self.home/(sid+'.json'),record)
        if job:self.send('step_ack',sid=sid,job=job,after=data['after'])
        else:self.send('ack',sid=sid,after=data['after'])

    def tick(self):
        if (self.home/'sending.json').exists():self.upload()
        job=self.send('poll',projects=True,version=getattr(self,'version','script'),protocol=2,label=socket.gethostname()[:64],**self.path_reply)
        self.path_reply={}
        if job.get('identify'):
            identities={}
            for sid in job['identify']:
                try:identities[sid]=self.binding(self.record(sid))
                except (ValueError,OSError,KeyError):pass
            if identities:self.send('identify',bindings=identities)
        if job.get('refresh'):
            try:self.refresh(job['refresh'])
            except (OSError,ValueError,KeyError) as err:
                if not (self.home/'sending.json').exists():
                    self.send('error',message=str(err)[:140] if isinstance(err,ValueError) else 'Folder unavailable')
        sid=job.get('show')
        if sid and sf.ID.fullmatch(sid) and (self.home/(sid+'.json')).is_file():
            self.path_reply=dict(path_id=sid,folder=json.loads((self.home/(sid+'.json')).read_bytes())['root'])
        if job.get('configure') and hasattr(self,'configure'):self.configure()
        if job.get('pick'):
            try:
                with self.waiting('pick'):selection=picker()
                if selection:self.stage(*selection)
                else:self.send('error',message='Selection cancelled')
            except Exception as err:
                self.send('error',message=str(err)[:160] if isinstance(err,ValueError) else 'Folder unavailable')
        for sid,jid in job.get('steps',[]):
            try:self.deliver(sid,jid)
            except (ValueError,FileNotFoundError,PermissionError) as err:
                self.send('step_conflict',sid=sid,job=jid,message=str(err)[:140] if isinstance(err,ValueError) else 'Local file unavailable')
        for sid in job.get('ready',[]):
            try:self.deliver(sid)
            except (ValueError,FileNotFoundError,PermissionError) as err:
                self.send('conflict',sid=sid,message=str(err)[:140] if isinstance(err,ValueError) else 'Local file unavailable')

    def loop(self,stop):
        while not stop.wait(3):
            try:self.tick()
            except Exception as err:
                if type(err).__name__!=self.last_error:print('Companion waiting:',type(err).__name__)
                self.last_error=type(err).__name__
