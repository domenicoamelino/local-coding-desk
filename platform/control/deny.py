import os,socket,threading,http.server as h
class H(h.BaseHTTPRequestHandler):
 def do_GET(self):self.send_error(403)
def main():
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
