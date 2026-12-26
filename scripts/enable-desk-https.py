"""Linux operator setup. Uses existing device registration. No sudo or changes to Serve."""
from pathlib import Path
import argparse,json,os,re,subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'apps/server'))
import syncfiles as sf

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--pc',required=True,help='Tailscale address of the paired laptop')
    parser.add_argument('--device',default='',help='Public 64-character device identifier, never the secret')
    parser.add_argument('--port',default=8447,type=int)
    args=parser.parse_args()
    os.umask(0o077)
    home=Path(os.environ['LCD_HOME']).resolve()
    web=home/'web'
    if os.getuid()==0 or (args.device and (not re.fullmatch('[a-f0-9]{64}',args.device) or not (web/'devices'/args.device).is_file())):
        raise SystemExit('Use the private Desk account and a registered device')
    if not 1024<=args.port<=65535:raise SystemExit('Invalid port')
    d=json.loads(subprocess.check_output(['tailscale','status','--json']))
    peers=[p for p in d['Peer'].values() if args.pc in p['TailscaleIPs']]
    if len(peers)!=1 or peers[0].get('Tags') or peers[0]['UserID']!=d['Self']['UserID']:
        raise SystemExit('Select an untagged laptop owned by the same Tailscale user')
    login=d['User'][str(peers[0]['UserID'])]['LoginName']
    name=d['Self']['DNSName'].rstrip('.')
    if not re.fullmatch(r'[a-z0-9.-]+\.ts\.net',name) or not login:raise SystemExit('Check tailnet DNS and identity')
    origin=f'https://{name}:{args.port}'
    if any(not re.fullmatch(r'/[A-Za-z0-9_./-]+',str(p)) for p in (ROOT,home)):raise SystemExit('Use simple absolute paths')
    if len(str(web/'desk.sock').encode())>=108:raise SystemExit('Shorten LCD_HOME')
    cfg=dict(origin=origin,login=login,addresses=peers[0]['TailscaleIPs'],device=args.device)
    if (web/'https.json').exists() and json.loads((web/'https.json').read_bytes())!=cfg:
        raise SystemExit('Back up and remove old HTTPS configuration before changing device')
    sf.save(web/'https.json',cfg)
    unit=f"""[Unit]
Description=Local Coding Desk (SSH and private HTTPS)
After=network.target

[Service]
Type=simple
WorkingDirectory={ROOT}
Environment=LCD_HOME={home}
UMask=0077
ExecStart=/usr/bin/python3 -B {ROOT}/apps/server/webdesk.py serve
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
"""
    sf.atomic(web/'lcd-web4.service',unit.encode())
    print(origin)
    print(f'sudo tailscale serve --bg --https={args.port} unix:{web}/desk.sock')

if __name__=='__main__':main()
