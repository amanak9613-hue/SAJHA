from .orders import *

def listing(db,u,d,method):
    uid=u["id"]
    old=None
    if method in ("PUT","DELETE"):
        old=db.get("products",field(d,"id"))
        require(old and old["owner"]==uid and not old["deleted"])
        require(not any(r["status"] not in TERMINAL for r in db.find("deals",product=old["id"])),"An open request locks this listing. Finish or cancel it first.",409)
        if method=="DELETE":
            old["deleted"]=True
            db.put("products",old)
            return
    p=old or dict(owner=uid,hidden=False,deleted=False,featured=False)
    photos=d.get("photos")
    require(isinstance(photos,list) and 1<=len(photos)<=6 and all(isinstance(s,str) and (s in p.get("photos",[]) or owns(db,uid,s)) for s in photos),"Upload 1–6 photos.",400)
    for key,opts in [("kind",KINDS),("category",CATS),("condition",CONDITIONS)]:
        require(d.get(key) in opts,"Choose "+key+".",400)
        p[key]=d[key]
    p.update(name=field(d,"name",90),description=field(d,"description",1800),city=field(d,"city",80),
             area=field(d,"area",80),qty=number(d,"qty",1,10000),price=number(d,"price",1) if p["kind"] in ("Rent","Sell") else 0,
             deposit=0,late="",photos=photos,value=number(d,"value"),weight=number(d,"grams",0,10000000)/1000)
    if p["kind"]=="Rent":
        p.update(deposit=number(d,"deposit"),minimum=number(d,"minimum",1,365),maximum=number(d,"maximum",1,365),
            start=field(d,"start"),end=field(d,"end"),late=field(d,"late",500))
        require(p["minimum"]<=p["maximum"] and dates(p["start"],p["end"])>=p["minimum"] and p["end"]>=str(today()),"Invalid dates or rental duration.",400)
    if POSTGRES:
        from .nearby import pickup
        pickup(p,d)
    db.put("products",p)
    return {"id":p["id"]}

def change(db,u,method,path,d):
    uid=u["id"]
    if path=="products":
        return listing(db,u,d,method)
    if path=="upload":
        return upload(db,u,d)
    if path=="requests":
        return request_item(db,u,d)
    if path=="transition":
        return update(db,u,d)
    if path=="profile":
        phone=field(d,"phone",16,False)
        require(not phone or re.fullmatch(r"\+[1-9]\d{7,14}",phone),"Include country code, for example +919876543210.",400)
        if u["phone"]!=phone:
            u["phoneOK"]=False
        name=field(d,"name",60)
        if name!=u["name"]:
            u["identity"]="None"
        u.update(name=name,city=field(d,"city",80),bio=field(d,"bio",500,False),phone=phone,notify=d.get("notify") is True)
        db.put("members",u)
    elif path=="identity":
        require(u["identity"] not in ("Pending","Verified"))
        u["identity"]="Pending"
        db.put("members",u)
    elif path=="saved":
        key=field(d,"id")
        require(db.get("products",key))
        if key in u["saved"]:
            u["saved"].remove(key)
        else:
            u["saved"].append(key)
        db.put("members",u)
    elif path=="messages":
        recipient=field(d,"recipient")
        to=db.get("members",recipient)
        require(to and recipient!=uid and not to["disabled"])
        db.put("messages",dict(sender=uid,recipient=recipient,text=field(d,"text",1800)))
        notify(db,recipient,"Message from "+u["name"],"/messages/"+uid)
    elif path=="read":
        for item in db.find("alerts",user=uid):
            if item["user"]==uid and not item["read"]:
                item["read"]=True
                db.put("alerts",item)
    elif path=="reports":
        p=db.get("products",field(d,"id"))
        require(p and p["owner"]!=uid)
        db.put("reports",dict(product=p["id"],user=uid,text=field(d,"text",800),open=True))
    elif path=="reviews":
        r=db.get("deals",field(d,"id"))
        require(r and uid in (r["buyer"],r["owner"]) and r["status"]=="Completed")
        require(not any(x["deal"]==r["id"] and x["user"]==uid for x in db.all("reviews")),"Already reviewed.",409)
        target=r["buyer"] if uid==r["owner"] else r["owner"]
        db.put("reviews",dict(user=uid,target=target,deal=r["id"],rating=number(d,"rating",1,5),text=field(d,"text",600)))
        notify(db,target,"You received a review.","/profile")
    elif path=="admin":
        require(u["admin"])
        key=field(d,"id")
        action=field(d,"action")
        if action=="moderate":
            p=db.get("products",key)
            require(p and not p["deleted"])
            p["hidden"]=not p["hidden"]
            db.put("products",p)
            notify(db,p["owner"],p["name"]+(" was hidden by a moderator." if p["hidden"] else " was restored."),"/profile")
        elif action=="close":
            report=db.get("reports",key)
            require(report and report["open"])
            report.update(open=False,resolution=field(d,"text",600))
            db.put("reports",report)
            notify(db,report["user"],"Report closed · "+report["resolution"],"/alerts")
        else:
            m=db.get("members",key)
            require(m and not m["admin"])
            if action=="suspend":
                m["disabled"]=not m["disabled"]
                revoke(db,key)
            else:
                require(m["identity"]=="Pending" and action in ("approveID","rejectID"))
                if action=="approveID":
                    require(not DEMO and d.get("attest") is True and m["emailOK"] and m["phoneOK"] and not m.get("sample"),"Verified phone, email and a real in-person check are required.",400)
                    m.update(identity="Verified",checkedBy=uid,checkedAt=now())
                else:
                    m["identity"]="Declined"
                notify(db,key,"Identity review · "+m["identity"],"/profile")
            db.put("members",m)
    else:
        raise Invalid("Unknown endpoint.",404)
