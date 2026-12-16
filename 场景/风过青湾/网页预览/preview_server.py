"""仅在本机提供 M2 预览；不提供目录列表、上传或文件系统入口。"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit
import argparse, mimetypes, shutil, sys
ROOT=(Path(__file__).resolve().parent/'public').resolve()
class Page(BaseHTTPRequestHandler):
    def do_HEAD(self):self.reply(False)
    def do_GET(self):self.reply(True)
    def reply(self,body):
        port=self.server.server_port
        if self.headers.get('Host','') not in {f'127.0.0.1:{port}',f'localhost:{port}'}:return self.send_error(403)
        try:
            q=unquote(urlsplit(self.path).path)
            if '\x00' in q or '\\' in q or any(t.startswith('.') for t in q.split('/') if t):return self.send_error(404)
            p=(ROOT/(q.lstrip('/') or 'index.html')).resolve();p.relative_to(ROOT)
            if not p.is_file():return self.send_error(404)
            n=p.stat().st_size;typ={'.js':'text/javascript','.json':'application/json','.bin':'application/octet-stream'}.get(p.suffix.lower()) or mimetypes.guess_type(str(p))[0] or 'application/octet-stream'
            self.send_response(200);self.send_header('Content-Type',typ+('; charset=utf-8' if typ.startswith('text/') else ''));self.send_header('Content-Length',str(n));self.send_header('Cache-Control','no-cache');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.end_headers()
            if body:
                with p.open('rb') as f:shutil.copyfileobj(f,self.wfile,128*1024)
        except (BrokenPipeError, ConnectionResetError):pass
        except (ValueError,OSError):self.send_error(404)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=5183);args=p.parse_args();httpd=ThreadingHTTPServer(('127.0.0.1',args.port),Page); print('风过青湾 — http://127.0.0.1:'+str(httpd.server_port)+'/',flush=True);httpd.serve_forever()
