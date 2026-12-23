import base64, hashlib, secrets, hmac, time, re
from .storage import *

class Invalid(Exception):
    def __init__(self,message,status=400):
        self.status=status
        super().__init__(message)

def require(ok,msg="Access denied.",status=403):
    if not ok:
        raise Invalid(msg,status)

def field(d,k,limit=160,required=True):
    x=d.get(k,"")
    require(isinstance(x,str) and len(x.strip())<=limit and (not required or x.strip()),f"Check {k} (up to {limit} characters).",400)
    return x.strip()

def number(d,k,low=0,high=10000000):
    s=str(d.get(k,""))
    require(re.fullmatch(r"[0-9]{1,9}",s) and low<=int(s)<=high,f"Enter a whole number for {k} between {low} and {high}.",400)
    return int(s)

def password_hash(raw,salt=None):
    require(isinstance(raw,str) and 8<=len(raw)<=128,"Use a password with 8–128 characters.",400)
    salt=salt or secrets.token_hex(16)
    return salt+"."+hashlib.scrypt(raw.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()

def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()

def issue(db,u):
    expires=int(time.time())+86400
    key=os.getenv("JWT_SECRET")
    if key:
        import jwt
        token=jwt.encode(dict(sub=u["id"],exp=expires,jti=ident(),iat=int(time.time())),key,algorithm="HS256")
    else:
        require(DEMO)
        token=secrets.token_urlsafe(48)
    db.put("sessions",dict(id=digest(token),user=u["id"],expires=expires))
    return {"token":token}

def current(db,token):
    if not token:
        return None
    s=db.get("sessions",digest(token))
    if not s or time.time()>s["expires"]:
        return None
    if os.getenv("JWT_SECRET"):
        import jwt
        try:
            if jwt.decode(token,os.environ["JWT_SECRET"],algorithms=["HS256"])["sub"]!=s["user"]:
                return None
        except jwt.InvalidTokenError:
            return None
    u=db.get("members",s["user"])
    return u if u and not u["disabled"] else None

def revoke(db,uid):
    for s in db.find("sessions",user=uid):
        db.remove("sessions",s["id"])

def auth(db,path,d,u,token):
    from .seed import member
    from .services import deliver
    email=field(d,"email",160,False).lower()
    person=next(iter(db.find("members",email=email)),None) if email else None
    if path=="logout":
        db.remove("sessions",digest(token))
        return {}
    if path=="signup":
        require(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",email) and not person,"Enter a valid, unused email.",400)
        city=field(d,"city",80)
        obj=member(field(d,"name",60),email,city,d.get("password"))
        return issue(db,db.put("members",obj))
    if path=="login":
        require(person and not person["disabled"] and hmac.compare_digest(person["password"],password_hash(d.get("password"),person["password"].split(".")[0])),"Invalid credentials or suspended account.",401)
        return issue(db,person)
    purpose=field(d,"purpose")
    require(purpose in ["reset","email","phone"])
    if purpose!="reset":
        require(u,"Sign in first.",401)
        person=u
    if not person:
        return {}
    target=person["phone" if purpose=="phone" else "email"]
    require(target,"Save your phone number in Settings first.",400)
    key=digest(purpose+":"+person["id"])
    ch=db.get("challenges",key)
    if path=="code":
        require(not ch or ch["sent"]+30<=time.time(),"Please wait 30 seconds to resend.",429)
        code=f"{secrets.randbelow(1000000):06d}"
        simulated=DEMO
        if not simulated:
            deliver(target,"Your SAJHA code is "+code+". It expires in 10 minutes.",purpose=="phone")
        db.put("challenges",dict(id=key,code=digest(code+key),sent=time.time(),target=target,attempts=0,simulated=simulated))
        return {"demoCode":code} if simulated else {}
    require(path=="verify" and ch and ch["target"]==target and ch["sent"]+600>time.time() and ch["attempts"]<5,"Request a fresh code.",400)
    if not hmac.compare_digest(ch["code"],digest(field(d,"code",6)+key)):
        ch["attempts"]+=1
        db.put("challenges",ch)
        return {"error":"Invalid code."}
    if purpose=="reset":
        person["password"]=password_hash(d.get("password"))
        revoke(db,person["id"])
    elif not ch["simulated"] and not DEMO:
        person[purpose+"OK"]=True
    db.remove("challenges",key)
    db.put("members",person)
    return {"simulated":ch["simulated"]}
