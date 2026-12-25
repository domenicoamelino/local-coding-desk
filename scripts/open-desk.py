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
    ssh=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10']
    tunnel=subprocess.Popen(ssh+['-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=30','-N','-L',f'127.0.0.1:{port}:127.0.0.1:{port}',args.host])
    try:
        token=subprocess.check_output(ssh+[args.host,f'cd "$HOME/{args.root}" && export LCD_HOME="$HOME/{args.data}" && sh scripts/engine-web.sh && python3 -B apps/server/webdesk.py ticket'],text=True,timeout=45).strip()
        if not re.fullmatch(r'[\w-]{43}',token):raise RuntimeError('Invalid response')
        time.sleep(1)
        if tunnel.poll() is not None:raise RuntimeError('Tunnel failed')
        webbrowser.open(f'http://127.0.0.1:{port}/#'+token)
        print('Desk open. Keep this window open for the secure connection. Ctrl+C to close.')
        while tunnel.poll() is None:
            time.sleep(2)
    except KeyboardInterrupt:pass
    finally:
        if tunnel.poll() is None:tunnel.terminate()

if __name__=='__main__':main()
