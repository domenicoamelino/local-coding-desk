import os,socket,threading,http.server as h
from portal import H,monitor
def main():
 import conversation
 conversation.start()
 try:
  import smart_bridge
  smart_bridge.start()
 except Exception:
  import traceback
  traceback.print_exc()
 threading.Thread(target=monitor,daemon=True).start()
 servers=[]
 for n in range(3,5):
  sock=socket.socket(fileno=n)
  server=h.ThreadingHTTPServer(sock.getsockname(),H,bind_and_activate=False)
  server.socket.close()
  server.socket=sock
  servers.append(server)
 for server in servers:threading.Thread(target=server.serve_forever,daemon=True).start()
 threading.Event().wait()
if __name__=='__main__':main()
