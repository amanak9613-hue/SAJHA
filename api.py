from .services import *

def state(db,u):
    uid=u and u["id"]
    admin=bool(u and u["admin"])
    users=db.all("members")
    public={m["id"]:{k:m[k] for k in ("id","name","city","bio","emailOK","phoneOK","identity","disabled","admin")} for m in users}
    products=[p for p in db.all("products") if admin or p["owner"]==uid or (not p["deleted"] and not p["hidden"] and not public[p["owner"]]["disabled"])]
    deals=db.all("deals")
    my={k:v for k,v in u.items() if k!="password"} if u else None
    records=[r for r in deals if r["status"]=="Completed"]
    return dict(products=products,users=public,me=my,demo=DEMO,db=DB_LABEL,spatial=POSTGRES,
        cities=CITIES,categories=CATS,conditions=CONDITIONS,kinds=KINDS,today=str(today()),
        messages=[r for r in db.all("messages") if uid in (r["sender"],r["recipient"])],
        alerts=db.find("alerts",user=uid) if uid else [],reviews=db.all("reviews"),
        reports=db.all("reports") if admin else [],
        deals=[r for r in deals if admin or uid in (r["buyer"],r["owner"])],
        holds=[{k:r[k] for k in ("product","qty","start","end")} for r in deals if r["status"] not in ["Requested","Cancelled","Rejected","Completed"]],
        impact=[{k:r[k] for k in ("kind","qty","weight","value","total","product","category")} for r in records])

def dispatch(method,path,d,token):
    require(isinstance(d,dict),"Invalid data.",400)
    if path=="nearby":
        require(method=="POST" and POSTGRES,"Nearby search needs PostgreSQL and PostGIS.",404)
        from .nearby import nearby
        with transaction(False) as db:
            return nearby(db,d)
    with transaction(method!="GET") as db:
        u=current(db,token)
        if method=="GET":
            require(path=="state","Unknown endpoint.",404)
            return state(db,u)
        if path.startswith("auth/"):
            result=auth(db,path[5:],d,u,token)
        else:
            require(u,"Sign in to continue.",401)
            from .actions import change
            result=change(db,u,method,path,d) or {}
    for args in db.outbox:
        try:
            deliver(*args)
        except Invalid:
            logging.warning("Notification email failed. In-app notification saved.")
    return result
