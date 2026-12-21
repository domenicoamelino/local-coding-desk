"""Exercise a new worktree and OpenCode without a model, relay or host listener."""
import base64
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess as sp
import tempfile
import time

from setup import stage


def request(path, password=None):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(4)
        client.connect(str(path))
        header = b""
        if password:
            token = base64.b64encode(b"opencode:" + password)
            header = b"Authorization: Basic " + token + b"\r\n"
        client.sendall(b"GET /api/model HTTP/1.1\r\nHost: 127.0.0.1:4096\r\n" +
                       header + b"Connection: close\r\n\r\n")
        return read_response(client)


def read_response(client):
    with http.client.HTTPResponse(client) as result:
        result.begin()
        return result.status, result.read(1048576)


def rehearse():
    os.umask(0o077)
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        root = Path(tmp) / "fresh"
        stage(root, "lab@example.invalid")
        platform = root / "platform"
        sp.run(["phase4/task", "blank", "welcome"], cwd=platform, check=True)
        sp.run(["phase4/launch", "welcome", "probe"], cwd=platform, check=True)
        link = root / "link"
        link.mkdir()
        with sp.Popen(["phase4/launch", "welcome", "offline-check"],
                      cwd=platform) as proc:
            try:
                time.sleep(1)
                for _ in range(60):
                    if proc.poll() is not None:
                        raise SystemExit("OpenCode exited during startup. Check binary and profile.")
                    try:
                        response = request(link / "ui")
                        if response:
                            break
                    except (OSError, http.client.HTTPException):
                        pass
                    time.sleep(0.5)
                else:
                    raise SystemExit("OpenCode did not respond")
                if response[0] != 401:
                    raise SystemExit("Expected 401 on anonymous model request")
                password = (root / "web/password").read_bytes().strip()
                profile = json.loads((platform / "web3/profile.json").read_text())
                expected = set(profile["providers"]["local"]["models"])
                for _ in range(20):
                    status, body = request(link / "ui", password)
                    if status != 200:
                        raise SystemExit("Check OpenCode API and authentication")
                    models = json.loads(body)["data"]
                    if models:
                        if any(m["providerID"] != "local" for m in models):
                            raise SystemExit("Unexpected external provider")
                        if expected and expected <= {m["modelID"] for m in models}:
                            break
                    time.sleep(.5)
                else:
                    raise SystemExit("Check OpenCode V2 and the local provider profile")
                print("PASS authenticated model catalog and anonymous denial")
            finally:
                proc.terminate()
                try:
                    proc.wait(5)
                except sp.TimeoutExpired:
                    proc.kill()


if __name__ == "__main__":
    rehearse()
