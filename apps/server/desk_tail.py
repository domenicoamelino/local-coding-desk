"""Owner-only Tailscale Serve transport. Never accept identity on a TCP socket."""
import ipaddress
import json
import os
import re
import secrets
import socketserver
import stat
import threading
import time


def peer(headers, config):
    if headers.get_all('Tailscale-User-Login') != [config['login']]:return None
    if headers.get_all('Host') not in (['localhost'],[config['origin'][8:]]):return None
    ips=headers.get_all('X-Forwarded-For') or []
    if len(ips)!=1:return None
    try:return str(ipaddress.ip_address(ips[0].strip()))
    except ValueError:return None


def start(home, handler):
    path=home/'https.json'
    if not path.exists():return
    if home.stat().st_mode & 0o077:raise ValueError('Private web directory required')
    config=json.loads(path.read_bytes())
    if not re.fullmatch(r'https://[a-z0-9.-]+\.ts\.net:[0-9]{1,5}',config['origin']):raise ValueError('Invalid tailnet origin')
    device=config['device']
    if not config['login'] or (device and (not re.fullmatch('[a-f0-9]{64}',device) or not (home/'devices'/device).is_file())):
        raise ValueError('Pair an owner device first')
    sock=home/'desk.sock'
    if sock.exists():
        if not stat.S_ISSOCK(sock.lstat().st_mode):raise ValueError('Unexpected socket path')
        sock.unlink()
    class Private(socketserver.ThreadingMixIn,socketserver.UnixStreamServer):
        daemon_threads=True
        timeout=30
    server=Private(str(sock),handler)
    server.tail=config
    os.chmod(sock,0o600)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server


def login(sessions,paired,client,device):
    now=time.time()
    for k,t in list(sessions.items()):
        if t<now:
            sessions.pop(k,None)
            paired.pop(k,None)
    key='tail:'+client+':'+secrets.token_urlsafe(32)
    sessions[key]=now+28800
    paired[key]=device
    return key.rsplit(':',1)[1]
