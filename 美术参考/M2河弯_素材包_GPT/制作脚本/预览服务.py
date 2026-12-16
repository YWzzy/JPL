"""仅显示本包的素材总览、三机位对照和标准命名的 PNG；不列目录，不暴露工作区。"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,unquote
import shutil, sys, mimetypes
base=Path(__file__).resolve().parents[1]
allowed={p.name for p in base.glob('*.png') if p.name.startswith(('TARGET_','TEX_','CARD_'))}|{'素材总览.html','预览与说明/三机位原渲染与目标图.jpg'}
class Gallery(BaseHTTPRequestHandler):
    def do_GET(self):self.answer(True)
    def do_HEAD(self):self.answer(False)
    def answer(self,body):
        if self.headers.get('Host','') not in {f'localhost:{self.server.server_port}',f'127.0.0.1:{self.server.server_port}'}:return self.send_error(403)
        path=unquote(urlsplit(self.path).path[1:]) or '素材总览.html'
        if path not in allowed:return self.send_error(404)
        p=base/path
        if not p.is_file():return self.send_error(404)
        self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(p.name)[0]+('; charset=utf-8' if p.suffix=='.html' else ''));self.send_header('Content-Length',str(p.stat().st_size));self.send_header('Cache-Control','no-cache');self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
        if body:
            try:
                with p.open('rb') as f:shutil.copyfileobj(f,self.wfile)
            except (BrokenPipeError,ConnectionResetError):pass
if __name__=='__main__':
    port=int(sys.argv[1]) if len(sys.argv)>1 else 5184
    ThreadingHTTPServer(('127.0.0.1',port),Gallery).serve_forever()
