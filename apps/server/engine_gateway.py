"""Run-local Unix socket. Only the pinned inference request can cross the sandbox."""
import json
import http.client
import http.server
import socketserver
import threading
import time
from urllib.parse import urlsplit


def available():
    with open('/proc/meminfo') as f:
        return next(int(x.split()[1]) // 1024 for x in f if x.startswith('MemAvailable:'))


def endpoint(profile):
    url = urlsplit(profile['developer']['endpoint'])
    if url.hostname != '127.0.0.1' or url.scheme != 'http' or not url.port:
        raise ValueError('MVP.2 requires an explicit loopback Ollama port')
    return url.port


def residents(cfg):
    conn = http.client.HTTPConnection('127.0.0.1', endpoint(cfg), timeout=5)
    try:
        conn.request('GET', '/api/ps')
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError('Model registry unavailable')
        return json.loads(response.read())['models']
    finally:
        conn.close()


def admission(cfg):
    dev = cfg['developer']
    models = residents(cfg)
    if any(m['name'] != dev['model'] for m in models):
        return 'Other model resident'
    if models and any(m.get('context_length') != dev['context'] for m in models):
        return 'Resident model context mismatch'
    # Cold-start allowance for this hardware profile, additional to the reserve.
    if available() < cfg['resources']['min_available_mib'] + (0 if models else 32768):
        return 'Waiting for RAM headroom'
    return ''


def payload(body, dev):
    if body.get('model') != dev['model'] or not isinstance(body.get('messages'), list):
        raise ValueError('Unexpected inference request')
    result = {k: body[k] for k in ('model','messages','tools','tool_choice','stream','stream_options',
                                   'temperature','top_p','stop','response_format') if k in body}
    if dev['model']=='qwen3coder-opencode:128k':
        for msg in body['messages']:
            content=msg.get('content')
            if isinstance(content,list) and any(x.get('type')!='text' for x in content):
                raise ValueError('Coder supports text only')
    result['max_tokens'] = dev['output']
    return result


class Proxy(getattr(socketserver,'UnixStreamServer',object)):
    def __init__(self, path, cfg, record):
        if not hasattr(socketserver,"UnixStreamServer"):
            raise RuntimeError("Linux required")
        self.cfg, self.record, self.count = cfg, record, 0
        self.job = path.parent.parent
        super().__init__(str(path), Handler)
        self.thread = threading.Thread(target=self.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.shutdown()
        self.server_close()


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        srv = self.server
        if self.path != '/v1/chat/completions' or self.headers.get('Transfer-Encoding'):
            return self.send_error(403)
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if not 0 < n <= 16000000:
                return self.send_error(413)
            data = payload(json.loads(self.rfile.read(n)), srv.cfg['developer'])
        except (ValueError, TypeError, AttributeError):
            return self.send_error(400)
        srv.count += 1
        conn = http.client.HTTPConnection('127.0.0.1', endpoint(srv.cfg), timeout=310)
        sent = False
        try:
            reason = admission(srv.cfg)
            if reason:
                srv.record('blocked', reason=reason)
                return self.send_error(409, reason)
            if isinstance(srv,Proxy) and (srv.job/'expert-advice.json').is_file():
                from intervention import inject
                inject(srv.job,data,srv.record,srv.count)
            started = time.monotonic()
            srv.record('inference', number=srv.count, available_mib=available(),
                       images=sum(1 for m in data['messages'] if isinstance(m.get('content'),list)
                                  for item in m['content'] if item.get('type')=='image_url'))
            conn.request('POST', self.path, json.dumps(data).encode(), {'Content-Type':'application/json'})
            response = conn.getresponse()
            self.send_response(response.status)
            self.send_header('Content-Type', response.getheader('Content-Type','application/json'))
            self.end_headers()
            sent = True
            pending=b''
            usage={}
            while chunk := response.read1(65536):
                self.wfile.write(chunk)
                pending+=chunk
                lines=pending.split(b'\n')
                pending=lines.pop()[-65536:]
                for line in lines:
                    if b'"usage"' in line:
                        try:
                            info=json.loads(line.removeprefix(b'data:').strip()).get('usage')
                            if isinstance(info,dict):usage={k:info[k] for k in ('prompt_tokens','completion_tokens') if type(info.get(k))==int}
                        except (ValueError,AttributeError):pass
            models = residents(srv.cfg)
            srv.record('model_reply', number=srv.count, status=response.status,usage=usage,
                       seconds=round(time.monotonic()-started,2), available_mib=available(),
                       context=[m.get('context_length') for m in models])
        except (OSError, RuntimeError, http.client.HTTPException, ValueError) as e:
            srv.record('provider_error', reason=type(e).__name__)
            if not sent:
                self.send_error(503)
        finally:
            conn.close()
