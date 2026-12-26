"""Run on the owner PC. SSH authenticates each browser session."""
import argparse
import re
import socket
import subprocess
import time
import webbrowser

def main():
    parser=argparse.ArgumentParser()
    import json
    from pathlib import Path
    local=Path(__file__).resolve().parents[1]/'config'/'desk.local.json'
    defaults=json.loads(local.read_text(encoding='utf-8-sig')) if local.exists() else {}
    parser.add_argument('host',nargs='?',default=defaults.get('host'))
    parser.add_argument('root',nargs='?',default=defaults.get('root'),help='Linux repo path relative to home')
    parser.add_argument('data',nargs='?',default=defaults.get('data'),help='Linux LCD_HOME relative to home')
    args=parser.parse_args()
    if not all((args.host,args.root,args.data)) or not re.fullmatch(r'[\w][\w.@-]*',args.host) or not all(re.fullmatch(r'[\w-]+(?:/[\w.-]+)*',p) and '..' not in p for p in (args.root,args.data)):
        parser.error('Use a trusted SSH alias and simple paths relative to home')
    port=18746
    try:
        with socket.socket() as test:test.bind(('127.0.0.1',port))
    except OSError:
        parser.error('Port 18746 already in use. Close the prior launcher window before connecting again.')
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'apps/server'))
    import companion
    state=Path.home()/'.local-coding-desk'/companion.sf.digest((args.host+'/'+args.root+'/'+args.data).encode())[:16]
    client=companion.Client(state)
    def tick():
        # A configured HTTPS worker is the sole transfer consumer, even in SSH fallback.
        if not (state/'https.json').exists():client.tick()
    def configure():
        import tkinter as tk
        from tkinter import simpledialog,messagebox
        window=tk.Tk()
        window.withdraw()
        window.attributes('-topmost',True)
        values={}
        try:
            for field,info in [('host','Trusted SSH host or alias'),('root','Server source folder relative to home'),('data','Private data folder relative to home')]:
                value=simpledialog.askstring('Desk server',info,initialvalue=getattr(args,field),parent=window)
                if not value:return
                if '..' in value or not re.fullmatch(r'[\w][\w.@-]*' if field=='host' else r'[\w-]+(?:/[\w.-]+)*',value):
                    messagebox.showerror('Invalid value','Choose a trusted host and simple relative paths.',parent=window)
                    return
                values[field]=value
            if messagebox.askyesno('Change server','Use '+values['host']+' next time you launch Desk? Existing folders remain paired to their original server.',parent=window):
                companion.sf.save(local,values)
        finally:window.destroy()
    client.configure=configure
    ssh=['ssh','-n','-o','BatchMode=yes','-o','ConnectTimeout=10']
    while True:
        tunnel=None
        try:
            token=subprocess.check_output(ssh+[args.host,f'cd "$HOME/{args.root}" && export LCD_HOME="$HOME/{args.data}" && sh scripts/engine-web.sh && python3 -B apps/server/webdesk.py ticket --device {client.device}'],text=True,timeout=45).strip()
            if not re.fullmatch(r'[\w-]{43}',token):raise RuntimeError('Invalid response')
            tunnel=subprocess.Popen(ssh+['-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=3','-N','-L',f'127.0.0.1:{port}:127.0.0.1:{port}',args.host])
            time.sleep(1.5)
            if tunnel.poll() is not None:raise RuntimeError('Tunnel failed')
            tick()
            webbrowser.open(f'http://127.0.0.1:{port}/#'+token)
            print('Keep this window open for synchronization. Ctrl+C to close. Backups:',state/'backups')
            while tunnel.poll() is None:
                time.sleep(3)
                if tunnel.poll() is None:tick()
        except KeyboardInterrupt:return
        except (OSError,subprocess.SubprocessError) as err:
            print('Connection unavailable. Retrying in ten seconds.',type(err).__name__)
        finally:
            if tunnel and tunnel.poll() is None:
                tunnel.terminate()
                tunnel.wait(timeout=10)
        time.sleep(10)

if __name__=='__main__':main()
