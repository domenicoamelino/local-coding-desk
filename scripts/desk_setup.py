"""Per-user Windows Desk installer and notification-area worker."""
import json, os, sys, shutil, subprocess, time, threading, tempfile, secrets
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, simpledialog
import pystray
from PIL import Image, ImageDraw
import companion
import winreg
import msvcrt

VERSION='6C.1'
NAME='Local Coding Desk Companion'
RUN=r'Software\Microsoft\Windows\CurrentVersion\Run'


def startup(exe,remove=False):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,RUN) as key:
        cmd=subprocess.list2cmdline([str(exe),'--run'])
        try:old=winreg.QueryValueEx(key,NAME)[0]
        except FileNotFoundError:old=None
        if remove:
            if old==cmd:winreg.DeleteValue(key,NAME)
        else:
            if old and old!=cmd:raise ValueError('Another startup registration exists')
            winreg.SetValueEx(key,NAME,0,winreg.REG_SZ,cmd)


def worker(home,exe):
    settings=home/'https.json'
    cfg=json.loads(settings.read_text(encoding='utf-8-sig'))
    client=companion.Client(home,cfg['origin'])
    if client.device!=cfg['device']:raise ValueError('Device mismatch')
    stop=threading.Event()
    wake=threading.Event()
    def close(icon,item):
        stop.set()
        wake.set()
    def remove(icon,item):
        import ctypes
        if ctypes.windll.user32.MessageBoxW(None,'Remove automatic startup and quit? Pairing and backups will be retained.',NAME,4)==6:
            startup(exe,True)
            close(icon,item)
    image=Image.new('RGB',(64,64),'#fb5b22')
    ImageDraw.Draw(image).line([(26,16),(10,32),(26,48),(38,16),(54,32),(38,48)],fill='white',width=5)
    item=pystray.MenuItem
    icon=pystray.Icon('LCD',image,NAME,pystray.Menu(
        item('Reconnect',lambda: wake.set()),item('Disable startup and quit',remove),item('Quit',close)))
    def poll(icon):
        icon.visible=True
        last=None
        written=0
        client.version=VERSION
        while settings.exists() and not stop.is_set():
            try:
                client.tick()
                state='Connected'
            except Exception as err:
                state='Waiting · '+type(err).__name__
            if last!=state or time.time()-written>30:
                written=time.time()
                icon.title=NAME+' · '+state
                companion.sf.save(home/'companion-status.json',dict(pid=os.getpid(),state=state,time=written))
                last=state
            wake.wait(3 if state=='Connected' else 10)
            wake.clear()
        icon.stop()
    icon.run(poll)


def install(home,exe):
    cfg=home/'https.json'
    if cfg.exists():
        origin=json.loads(cfg.read_text(encoding='utf-8-sig'))['origin']
        if not messagebox.askyesno(NAME,'Update or restart the existing connection to '+origin+' at sign-in?'):return
    else:
        raw=simpledialog.askstring(NAME,'Paste the pairing text from Desk → Settings on this laptop.')
        if not raw:return
        origin,code=raw.strip().split()
        if not messagebox.askyesno(NAME,'Connect to '+origin+' and start at Windows sign-in? You approve each folder separately.'):return
        client=companion.Client(home,origin)
        client.send('pair',code=code)
        companion.sf.save(cfg,dict(origin=origin,device=client.device))
    if Path(sys.executable).resolve()!=exe:
        tmp=exe.with_suffix('.tmp')
        shutil.copyfile(sys.executable,tmp)
        os.replace(tmp,exe)
    startup(exe)
    subprocess.Popen([str(exe),'--run'],cwd=home)
    messagebox.showinfo(NAME,'Installed. Check the tray icon and Desk → Settings for connection status.')


def main():
    if sys.argv[1:]==['--self-test']:
        with tempfile.TemporaryDirectory() as tmp:
            root=tk.Tk()
            root.withdraw()
            c=companion.Client(Path(tmp),'https://example.ts.net:8447')
            assert len(c.device)==64 and c.remote
            Image.new('RGB',(64,64)).save(Path(tmp)/'test.png')
            root.destroy()
        return
    home=Path(os.environ['LOCALAPPDATA'])/'LocalCodingDesk'/'Companion'
    home.mkdir(parents=True,exist_ok=True)
    exe=(home/'DeskCompanion.exe').resolve()
    if sys.argv[1:]==['--run']:
        with (home/'worker.lock').open('a+b') as handle:
            handle.seek(0)
            try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:return
            worker(home,exe)
        return
    root=tk.Tk()
    root.withdraw()
    try:install(home,exe)
    except Exception:
        messagebox.showerror(NAME,'Setup failed. Quit any running copy, check Tailscale and generate a fresh pairing code if needed.')
    root.destroy()


if __name__=='__main__':main()
