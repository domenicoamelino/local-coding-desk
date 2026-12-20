"""Return one bit for a loopback connection to the two Serve backends."""
import socket,struct
from pathlib import Path
def verified(src,dst):
 if dst not in (4105,4106) or not 1<=src<=65535:return False
 pair=[f'0100007F:{src:04X}',f'0100007F:{dst:04X}']
 for row in Path('/proc/net/tcp').read_text().splitlines()[1:]:
  cols=row.split()
  if cols[1:3]==pair and cols[3]=='01' and cols[7]=='0':return True
 return False
if __name__=='__main__':
 with socket.socket(fileno=3) as listener:
  while True:
   conn,_=listener.accept()
   with conn:
    conn.settimeout(0.5)
    try:
     ports=struct.unpack('!HH',conn.recv(4,socket.MSG_WAITALL))
     conn.sendall(b'Y' if verified(*ports) else b'N')
    except (OSError,struct.error):pass
