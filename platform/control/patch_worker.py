"""Fixed worker. Read only JSON on stdin. Never import or execute project code."""
import os,sys,stat,secrets,hashlib,json,re

def apply(text,edits):
 if not isinstance(edits,list) or not 1<=len(edits)<=12:raise ValueError('Invalid edit count')
 spans=[]
 for pair in edits:
  if type(pair)!=list or len(pair)!=2 or not all(type(v)==str and v and '\0' not in v for v in pair):raise ValueError('Invalid replacement')
  old,new=pair
  start=text.find(old)
  if start<0 or text.find(old,start+1)!=-1 or old==new:raise ValueError('Missing, ambiguous or unchanged anchor')
  spans.append((start,start+len(old),new))
 end=len(text)
 for start,stop,new in sorted(spans,reverse=True):
  if stop>end:raise ValueError('Overlapping anchors')
  text=text[:start]+new+text[stop:]
  end=start
 if len(text.encode())>128000:raise ValueError('Patch too large')
 return text

def read(name):
 with os.fdopen(os.open(name,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY),'rb') as f:
  s=os.fstat(f.fileno())
  if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_size>128000 or s.st_uid!=os.getuid():raise ValueError('Unsafe file')
  return f.read(),s
def run():
 d=json.loads(sys.stdin.buffer.read(500000))
 name=d['name']
 if not re.fullmatch(r'(?:[a-zA-Z0-9_][a-zA-Z0-9_-]*/){0,5}[a-zA-Z0-9_][a-zA-Z0-9_.-]*\.(?:py|ts|tsx|js|jsx|mjs|cjs)',name):raise ValueError('Invalid path')
 for part in name.split('/')[:-1]:
  fd=os.open(part,os.O_NOFOLLOW|os.O_DIRECTORY|os.O_RDONLY)
  try:os.fchdir(fd)
  finally:os.close(fd)
 name=name.split('/')[-1]
 before,st=read(name)
 if hashlib.sha256(before).hexdigest()!=d['before']:raise ValueError('Stale file')
 after=apply(before.decode(),d['edits']).encode()
 if hashlib.sha256(after).hexdigest()!=d['after'] or before==after:raise ValueError('Invalid result')
 tmp='.patch-'+secrets.token_hex(16)
 with os.fdopen(os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_WRONLY,0o600),'wb') as f:
  try:
   f.write(after);f.flush();os.fchmod(f.fileno(),st.st_mode&0o777);os.fsync(f.fileno())
   current,now=read(name)
   if current!=before or now.st_ino!=st.st_ino or now.st_ctime_ns!=st.st_ctime_ns:raise ValueError('File changed')
   os.replace(tmp,name)
  finally:
   try:os.unlink(tmp)
   except FileNotFoundError:pass
 print(d['after'])
if __name__=='__main__':run()
