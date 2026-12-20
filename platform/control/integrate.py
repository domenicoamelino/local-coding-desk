from pathlib import Path
import json
p=Path('../web3/profile.json');d=json.loads(p.read_text())
d['mcp']={'servers':{'workspace':{'type':'local','command':['/usr/bin/python3','-I','/workspace.py'],'codemode':False}}}
d['permissions'].append(dict(action='workspace_*',resource='*',effect='allow'))
p.write_text(json.dumps(d,indent=2))
for f in ['launch','pilot']:
 p=Path('../phase4/'+f);s=p.read_text().replace('--ro-bind "$PWD/web3/server.py"', '--ro-bind "$PWD/control/platform_mcp.py" /workspace.py --ro-bind "$PWD/web3/server.py"')
 p.write_text(s)
p=Path('../web3/relay.py')
s=p.read_text().replace('  if self.path!=\'/v1/chat/completions\'',"""  if self.path=='/internal/workspace' and 0<size<=16000:
   data=json.loads(self.rfile.read(size))
   with socket.socket(socket.AF_UNIX) as u:
    u.settimeout(40);u.connect(os.path.expanduser('~/ai-coding/control-state/proposals.sock'))
    u.sendall(json.dumps([sys.argv[3] if len(sys.argv)==4 else 'pilot',data]).encode()+b'\\n')
    code,text=json.loads(u.makefile('rb').readline(100000))
   self.send_response(code);self.end_headers();self.wfile.write(text.encode());return
  if self.path!='/v1/chat/completions'""")
p.write_text(s)
