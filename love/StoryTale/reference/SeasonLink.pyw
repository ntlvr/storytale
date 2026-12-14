"""Launch the game and room together. Only the in-memory HTML copy receives a clock hook."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import secrets, threading, subprocess, webbrowser, re
base=Path(__file__).resolve().parent
clock=base/'season-clock.txt'
token='/'+secrets.token_hex(18)
source=(base/'Чернила — Ночное издание.html').read_bytes()
hook=b"""<script>
(()=>{let sent=-1, pending=false;
setInterval(async()=>{
 if(pending||typeof S==='undefined'||!S)return;
 const day=7*S.w+(S.d||0);
 if(!Number.isInteger(day)||day===sent)return;
 pending=true;
 try {const r=await fetch(location.pathname+'/clock/'+day,{method:'POST',cache:'no-store'});
 if(r.ok)sent=day;}catch(e){}finally{pending=false;}
},90)})();
</script>"""
marker=b'function fullDate(w=S.w,d=dayNow())'
assert source.count(marker)==1
page=source.replace(marker,hook.split(b'<script>')[1].split(b'</script>')[0]+marker)
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args): pass
 def do_GET(self):
  if self.path!=token: return self.send_error(404)
  self.send_response(200)
  self.send_header('Content-Type','text/html; charset=utf-8')
  self.send_header('Cache-Control','no-store')
  self.send_header('Referrer-Policy','no-referrer')
  self.send_header('Content-Length',str(len(page)))
  self.end_headers()
  self.wfile.write(page)
 def do_POST(self):
  match=re.fullmatch(token+'/clock/([0-9]{1,5})',self.path)
  if not match or int(match[1])>36400 or self.headers.get('Origin')!=origin: return self.send_error(403)
  try: clock.write_text(match[1],encoding='ascii')
  except OSError: return self.send_error(503)
  self.send_response(204)
  self.end_headers()
def start():
 global origin
 clock.write_text('0',encoding='ascii')
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 origin='http://127.0.0.1:'+str(server.server_port)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 return server,origin+token
if __name__=='__main__':
 server,url=start()
 try:
  proc=subprocess.Popen([r'D:\LOVE\love.exe',str(base/'Seasons.love'),'linked'],cwd=base)
  webbrowser.open(url)
  proc.wait()
 finally:
  server.shutdown()
  server.server_close()
