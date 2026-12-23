import os,secrets
from dotenv import load_dotenv
load_dotenv()
from server.api import *
from flask import Flask,request,send_from_directory,make_response,jsonify

app=Flask(__name__,static_folder=None)
app.config["MAX_CONTENT_LENGTH"]=6000000
if DEMO and not os.getenv("JWT_SECRET"):
    os.environ["JWT_SECRET"]=secrets.token_urlsafe(48)
if len(os.getenv("JWT_SECRET",""))<32:
    raise RuntimeError("Set JWT_SECRET with at least 32 random characters.")
if not DEMO and not (MYSQL or POSTGRES):
    raise RuntimeError("Configure PostgreSQL or MySQL for non-demo runs.")
initialize()

def cookie_name():
    # Cookies are shared across ports on localhost. Keep the portable demo isolated.
    return "sajha_pg" if POSTGRES else "sajha"

@app.errorhandler(Invalid)
def invalid(exc):
    return jsonify(error=str(exc)),exc.status

@app.after_request
def headers(resp):
    resp.headers["X-Content-Type-Options"]="nosniff"
    resp.headers["Referrer-Policy"]="same-origin"
    resp.headers["X-Frame-Options"]="DENY"
    if request.path.startswith(("/api/","/media/")):
        resp.headers["Cache-Control"]="no-store"
    return resp

@app.route("/api/<path:path>",methods=["GET","POST","PUT","DELETE"])
def api(path):
    if request.method!="GET":
        require(request.headers.get("X-Sajha")=="1" and request.is_json)
    data=dispatch(request.method,path,request.get_json() if request.method!="GET" else {},request.cookies.get(cookie_name(),""))
    token=data.pop("token",None)
    response=jsonify(data)
    if token:
        response.set_cookie(cookie_name(),token,httponly=True,samesite="Strict",secure=not DEMO,max_age=86400)
    elif path=="auth/logout":
        response.delete_cookie(cookie_name())
    return response

@app.get("/media/<key>")
def media(key):
    response=make_response(read_photo(key,request.cookies.get(cookie_name(),"")))
    response.mimetype="image/jpeg"
    return response

@app.get("/")
@app.get("/<path:path>")
def frontend(path="index.html"):
    return send_from_directory(ROOT/"dist",path)

if __name__=="__main__":
    from waitress import serve
    print("Starting SAJHA Flask on http://127.0.0.1:5206")
    serve(app,host="127.0.0.1",port=5206)
