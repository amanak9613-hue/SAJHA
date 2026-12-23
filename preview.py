"""Loopback-only portable demo using the same REST service as Flask."""
import os
os.environ.update(SAJHA_DEMO="1",DB_ENGINE="sqlite")
for key in ["JWT_SECRET","CLOUDINARY_URL"]:
    os.environ.pop(key,None)
from server.api import *
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlsplit
import traceback,mimetypes
mimetypes.add_type("application/javascript",".js")
mimetypes.add_type("text/css",".css")
mimetypes.add_type("image/svg+xml",".svg")

class Handler(BaseHTTPRequestHandler):
    def sendcontent(self,content,mime,status=200,cookie=None):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(content)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        if cookie is not None:
            self.send_header("Set-Cookie","sajha="+cookie+"; Path=/; HttpOnly; SameSite=Strict")
        self.end_headers()
        self.wfile.write(content)
    def serve(self):
        cookie=None
        status=200
        try:
            path=urlsplit(self.path).path
            host=self.headers.get("Host","").split(":")[0]
            require(host in ("127.0.0.1","localhost"))
            jar=SimpleCookie(self.headers.get("Cookie",""))
            tok=jar["sajha"].value if "sajha" in jar else ""
            if path.startswith("/media/"):
                return self.sendcontent(read_photo(path[7:],tok),"image/jpeg")
            if not path.startswith("/api/"):
                root=(ROOT/"dist").resolve()
                f=(root/path.lstrip("/")).resolve()
                require(root in f.parents or f==root)
                if not f.is_file():
                    f=root/"index.html"
                return self.sendcontent(f.read_bytes(),mimetypes.guess_type(f.name)[0] or "application/octet-stream")
            size=int(self.headers.get("Content-Length",0))
            require(0<=size<6000000 and (self.command=="GET" or self.headers.get("X-Sajha")=="1"))
            result=dispatch(self.command,path[5:],json.loads(self.rfile.read(size) or b"{}"),tok)
            cookie=result.pop("token","" if path.endswith("/logout") else None)
        except Invalid as e:
            result,status={"error":str(e)},e.status
        except Exception:
            traceback.print_exc()
            result,status={"error":"Unable to process request."},500
        self.sendcontent(json.dumps(result).encode(),"application/json",status,cookie)
    do_GET=do_POST=do_PUT=do_DELETE=serve

class Loopback(ThreadingHTTPServer):
    allow_reuse_address=False
    def server_bind(self):
        self.socket.bind(self.server_address)
        self.server_address=self.socket.getsockname()
        self.server_name,self.server_port=self.server_address

if __name__=="__main__":
    initialize()
    import threading, http.client, sys
    port=int(sys.argv[1]) if len(sys.argv)>1 else 5205
    with Loopback(("127.0.0.1",port),Handler) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        c=http.client.HTTPConnection("127.0.0.1",port,timeout=4)
        c.request("GET","/api/state")
        resp=c.getresponse()
        if resp.status!=200 or "products" not in json.loads(resp.read()):
            raise SystemExit("Startup check failed.")
        print(f"SAJHA API ready at http://127.0.0.1:{port}",flush=True)
        if (ROOT/"dist"/"index.html").is_file():
            c.request("GET","/")
            page=c.getresponse()
            require(page.status==200 and b'id="root"' in page.read(),"Page startup check failed")
            print(f"Open http://127.0.0.1:{port}/ in your browser.",flush=True)
        else:
            print("Frontend build pending.",flush=True)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            server.shutdown()
