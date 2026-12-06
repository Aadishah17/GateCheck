"""Run locally: python server.py"""
import base64, binascii, json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from agent import analyze

ROOT = Path(__file__).resolve().parent
ASSETS = {"/":("static/index.html","text/html; charset=utf-8"),
          "/style.css":("static/style.css","text/css; charset=utf-8"),
          "/app.js":("static/app.js","application/javascript; charset=utf-8"),
          **{f"/samples/{n}.png":(f"fixtures/{n}.png","image/png") for n in ("match","short","wrong","ambiguous")}}
MAX = 7_000_000

class Handler(BaseHTTPRequestHandler):
    def emit(self, status, mime, content):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(content)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(content)
    def obj(self, status, value):
        self.emit(status,"application/json",json.dumps(value,ensure_ascii=False).encode())
    def do_GET(self):
        asset = ASSETS.get(urlsplit(self.path).path)
        if not asset:
            return self.obj(404,{"error":"Not found."})
        return self.emit(200,asset[1],(ROOT/asset[0]).read_bytes())
    def do_POST(self):
        if self.path != "/api/check":
            return self.obj(404,{"error":"Not found."})
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0 < size <= MAX:
                return self.obj(413,{"error":"Request empty or too large. Keep photos under 5 MB."})
            if self.headers.get_content_type()!="application/json":
                return self.obj(415,{"error":"Send a JSON object."})
            body = json.loads(self.rfile.read(size))
            if not isinstance(body,dict):
                raise ValueError("Send a JSON object.")
            photo = base64.b64decode(body["photo_base64"],validate=True) if "photo_base64" in body else None
            out = analyze(body.get("order"),photo=photo,transcription=body.get("transcription"))
            self.obj(200,out)
        except (TypeError,ValueError,binascii.Error) as e:
            self.obj(400,{"error":str(e)})
        except RuntimeError as e:
            self.obj(503,{"error":str(e)})

if __name__=="__main__":
    port = int(os.environ.get("PORT","8080"))
    print(f"GateCheck at http://127.0.0.1:{port}",flush=True)
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
