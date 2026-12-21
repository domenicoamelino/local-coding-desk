"""Owner terminal for a dedicated Linux host. Run locally or inside SSH."""
import base64
import hashlib
import hmac
import http.client
import json
import re
import secrets
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode

STATE = Path.home() / "ai-coding/control-state"
ACTION = re.compile(r"/action/[A-Za-z0-9_-]{20,80}")
LINK = re.compile(r"\[Review (\w+) for [\w-]+\]\(https://[\w.-]+:8445(/action/[\w-]+)\)")


def safe(text):
    return "".join(c for c in text if c.isprintable() or c == "\n")


def exchange(port, path, headers, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=260 if port==4105 else 20)
    try:
        conn.request("GET" if body is None else "POST", path, body, headers)
        res = conn.getresponse()
        data = res.read(512001)
        if len(data)>512000:
            raise ValueError("Oversized response")
        return res.status, data.decode(), res.getheader("Location")
    finally:
        conn.close()


def ask(message, chat):
    key = (STATE/"smartini.key").read_bytes()
    if len(key)!=32 or not 1<=len(message)<=4000:
        raise ValueError("Check key or request length")
    body=json.dumps([int(time.time()),secrets.token_hex(16),message,chat]).encode()
    status,data,_=exchange(14197,"/proposal",{"X-Signature":hmac.digest(key,body,"sha256").hex()},body)
    if status!=200:
        raise ValueError("Manager refused request")
    return json.loads(data)["reply"]


class Form(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values=[]
        self.phrase=None
        self.csrf=None
        self.tag=None

    def handle_starttag(self,tag,attrs):
        self.tag=tag
        attrs=dict(attrs)
        if tag=="input" and attrs.get("name")=="csrf":
            self.csrf=attrs.get("value")

    def handle_endtag(self,tag):
        self.tag=None

    def handle_data(self,data):
        if self.tag in ("style","script","title"):
            return
        if self.tag=="strong":
            self.phrase=data
        if data.strip():
            self.values.append(data.strip())


def owner(path,body=None):
    if not ACTION.fullmatch(path):
        raise ValueError("Invalid owner action")
    credential="operator:"+(STATE/"operator").read_text().strip()
    headers={"Host":"127.0.0.1:14105","Origin":"http://127.0.0.1:14105",
             "Authorization":"Basic "+base64.b64encode(credential.encode()).decode(),
             "Content-Type":"application/x-www-form-urlencoded"}
    return exchange(4105,path,headers,body)


def review(path):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Interactive terminal required")
    status,data,_=owner(path)
    if status!=200:
        raise ValueError("Review unavailable or expired")
    form=Form()
    form.feed(data)
    print(safe("\n".join(form.values)))
    if not form.csrf or not form.phrase:
        return None
    phrase=input("Owner confirmation (Enter leaves pending)> ")
    if phrase!=form.phrase:
        print("No confirmation sent.")
        return path
    status,data,location=owner(path,urlencode(dict(csrf=form.csrf,phrase=phrase,decision="confirm")))
    if status==303 and ACTION.fullmatch(location or ""):
        print("Final Git review is separate. Switch away first. Use /git-review.")
        return location
    if status!=200:
        raise ValueError("Check status before retrying")
    result=Form()
    result.feed(data)
    print(safe("\n".join(result.values)))
    return None


def main():
    if not sys.stdin.isatty():
        raise SystemExit("Use a private interactive terminal or ssh -t")
    chat=secrets.token_hex(32)
    path=git=watch=None
    print("Coding Desk • help • /review • /git-review • /watch • /new • /quit")
    while True:
        try:
            line=input("You> ").strip()
            if line=="/quit":
                return
            if line=="/new":
                chat=secrets.token_hex(32)
                path=watch=None
                continue
            if line=="/review" and path:
                pending=review(path)
                if pending!=path:
                    path=None
                    if pending:
                        git=pending
                continue
            if line=="/git-review" and git:
                git=review(git)
                continue
            if line=="/watch" and watch:
                previous=None
                for _ in range(600):
                    reply=ask("watch "+watch,chat)
                    if reply!=previous:
                        print(safe(reply))
                    if not reply.startswith("LIVE ") and reply!="WAIT":
                        break
                    previous=reply
                    time.sleep(3)
                continue
            if not line or line.startswith("/"):
                print("No matching action. Send a request, or use help.")
                continue
            reply=ask(line,chat)
            for _ in range(90):
                if not re.fullmatch("B1_WAIT [0-9a-f]{32}",reply):
                    break
                time.sleep(2)
                reply=ask(reply,chat)
            if reply.startswith("B1_WAIT "):
                print("Timed out. Check show draft.")
                continue
            print(safe(reply))
            match=LINK.search(reply)
            if match and ACTION.fullmatch(match[2]):
                path=match[2]
                if match[1]=="team":
                    watch=hashlib.sha256(path.split("/")[-1].encode()).hexdigest()[:32]
                print("Use /review to read the owner form. Nothing confirmed.")
        except KeyboardInterrupt:
            print("\nStopped waiting. Check results before retrying.")
        except EOFError:
            return
        except (OSError,ValueError,KeyError,http.client.HTTPException):
            print("Unavailable or expired. Check manager status and results before retrying.")


if __name__=="__main__":
    main()
