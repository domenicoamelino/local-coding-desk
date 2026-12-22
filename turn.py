import gemma_context
import recovery,peers_runtime
from activity import Activity,last_failures
"""Guarded local OpenCode relay."""
import http.server, http.client, threading, json, subprocess, sys, pathlib, os
from pathlib import Path
base=Path(__file__).resolve().parent
model='gemma4:26b'
class Relay(http.server.BaseHTTPRequestHandler):
    def reject(self,message,status=400):
        body=json.dumps({'error':{'message':message,'type':'local_agent_error'}}).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def failure(self,kind,status=503):
        if self.server.activity.error(kind):
            return self.reject('Stopped after three consecutive failures: '+kind+'. Check the gateway or task before retrying.')
        return self.reject(kind,status)

    def do_POST(self):
        size=int(self.headers.get('Content-Length',-1))
        if self.path!='/v1/chat/completions' or not 0<size<4000000:return self.send_error(403)
        data=json.loads(self.rfile.read(size))
        if data.get('model')!=getattr(self.server,'selected',model):return self.send_error(403)
        with self.server.gate:
            activity=self.server.activity
            messages=data['messages']
            previous=len(messages)
            count=recovery.inspect(messages,self.server.project_root,activity) if hasattr(self.server,'project_root') else 0
            activity.observe(messages[:previous])
            blocked=count>=3 or last_failures(messages[:previous])>=3
            if blocked and getattr(self.server,'peers',None) and not any(t.get('function',{}).get('name')=='subagent' for t in data.get('tools',[])) and any(t.get('function',{}).get('name')=='edit' for t in data.get('tools',[])):
                self.server.peers.forced_block=messages[previous-1].get('tool_call_id') or str(previous)
            elif blocked:
                activity.log('blocked',reason='Repeated failed tool operation')
                return self.reject('Same tool operation failed three times. Send a new instruction to change approach. Existing files are preserved.')
            activity.begin()
            self.server.calls=activity.calls
            try:gemma_context.respond(self,data,getattr(self.server,'gateway_port',11435))
            except (BrokenPipeError,ConnectionResetError):
                activity.log('disconnected')
            except peers_runtime.AdmissionError as exc:
                activity.log('paused',reason=str(exc))
                self.reject(str(exc))
            except ValueError as exc:
                text=str(exc)
                if text not in {'Unsafe edit target','Protected project path','Wait for the other model or context to unload','Model state unavailable','Model unloaded. Restart session.','Context could not be verified','Gemma version could not be verified','Invalid native tool call','Unstructured tool message','Repeated identical calls','Unexpected generated child report','Stale patch','Invalid patch range','Unsupported text','Ambiguous range','Read selected lines first','Unsafe patch path','Invalid patch target','Invalid delegation'}:
                    text='Invalid model response or tool arguments. Check the last operation before retrying.'
                activity.log('blocked',reason=text)
                self.reject(text)
            except (KeyError,TypeError):
                self.failure('Model returned incomplete tool arguments or a malformed response')
            except (OSError,http.client.HTTPException):
                self.failure('UM870 connection interrupted. Check SSH, Tailscale and the model gateway')
