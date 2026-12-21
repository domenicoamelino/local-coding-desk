"""Cross-platform controller. Only the Linux target runs services."""
import argparse
import os
from pathlib import Path
import re
import shlex
import shutil
import socket
import subprocess
import sys
import time
import json
import http.client

ROOT = Path(__file__).resolve().parents[1]
NAME = "local-coding-desk"
SOURCE = "https://github.com/domenicoamelino/"+NAME+".git"
HOME = Path.home()
SYSTEM = ["systemctl","--user"]


def run(*cmd):
    print("+",shlex.join(str(v) for v in cmd),flush=True)
    subprocess.run(list(map(str,cmd)),check=True,cwd=ROOT)


def need(*names):
    missing=[name for name in names if not shutil.which(name)]
    if missing:
        raise SystemExit("Missing on target: "+", ".join(missing))


def free(*ports):
    for port in ports:
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1",port))
            except OSError:
                raise SystemExit(f"Port {port} unavailable. Keep existing services intact.")


def health(port,path):
    for _ in range(20):
        conn=http.client.HTTPConnection("127.0.0.1",port,timeout=3)
        try:
            conn.request("GET",path)
            response=conn.getresponse()
            body=response.read(32768)
            if response.status==200:
                return body
        except (OSError,http.client.HTTPException):
            pass
        finally:
            conn.close()
        time.sleep(2)
    raise SystemExit(f"Health check failed on loopback port {port}")


def remote(host,args):
    if not re.fullmatch(r"(?:[a-zA-Z0-9_][\w.-]*@)?[a-zA-Z0-9][a-zA-Z0-9.-]*",host):
        raise SystemExit("Use a verified SSH alias or user@hostname")
    cmd=["ssh","-o","StrictHostKeyChecking=yes"]
    if args==["clone"]:
        run(*cmd,host,shlex.join(["git","clone","--",SOURCE,NAME]))
        return
    if args[0]=="chat":
        cmd.append("-t")
    run(*cmd,host,"cd "+NAME+" && "+shlex.join(["python3","-B","tools/launch.py",*args]))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ssh",metavar="USER@HOST")
    parser.add_argument("action",choices=["clone",*ACTIONS])
    parser.add_argument("values",nargs="*")
    a=parser.parse_args()
    if a.ssh:
        return remote(a.ssh,[a.action,*a.values])
    if a.action=="clone":
        raise SystemExit("Clone is remote only. Run other commands from your local clone.")
    if sys.platform!="linux" or os.getuid()==0:
        raise SystemExit("Use a non-root Linux service account, or --ssh USER@HOST")
    if len(a.values)!=ACTIONS[a.action]:
        raise SystemExit(f"{a.action} expects {ACTIONS[a.action]} argument(s)")
    os.umask(0o077)
    execute(a.action,*a.values)


ACTIONS=dict(check=0,install=1,start=0,status=0,chat=0,stage=0,rehearse=0)
UNITS="um870-peer.socket um870-manager.socket um870-front.socket um870-code.service um870-manager.service".split()


def execute(action,*values):
    runtime=HOME/"ai-coding"
    if action=="chat":
        os.execv(sys.executable,[sys.executable,"-B",str(ROOT/"tools/chat.py")])
    if action=="stage":
        return run(sys.executable,"-B","install/test_stage.py")
    if action in ("install","check","rehearse"):
        need("git","bwrap")
        if not os.access(HOME/".local/bin/opencode",os.X_OK):
            raise SystemExit("Install OpenCode at ~/.local/bin/opencode")
        run(sys.executable,"-B","install/rehearse.py")
        if action=="rehearse":
            return
    if action in ("install","check"):
        need("git","bwrap","docker","tailscale","systemctl","curl","timeout","systemd-run","ollama")
        run(sys.executable,"-B","install/setup.py")
        run("/usr/bin/python3","-c","import jinja2")
        run("docker","info","--format","{{.ServerVersion}}")
        run("tailscale","status")
        run("ollama","list")
        run(*SYSTEM,"show","--property=Version")
        if action=="install":
            free(4096,4105,4106,14197)
            run(sys.executable,"-B","install/setup.py","--install",values[0])
        return
    if action=="start":
        if (HOME/"ai-platform").exists() or (runtime/"control-state/host-profile").read_text().strip()!="dedicated":
            raise SystemExit("Dedicated host required")
        run(*SYSTEM,"daemon-reload")
        run(*SYSTEM,"enable","--now",*UNITS)
    run(*SYSTEM,"is-active",*UNITS)
    with socket.create_connection(("127.0.0.1",14197),timeout=5):
        print("Signed bridge listening")


if __name__=="__main__":
    main()
