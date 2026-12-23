from .services import *

TERMINAL=("Completed","Rejected","Cancelled")

def dates(a,b):
    try:
        return (date.fromisoformat(b)-date.fromisoformat(a)).days+1
    except (ValueError,TypeError):
        raise Invalid("Choose valid dates.")

def rental_price(price,days):
    months,rest=divmod(days,30)
    weeks,single=divmod(rest,7)
    return price*(months*21+weeks*6+single)

def capacity(db,p,r):
    require(not (p["hidden"] or p["deleted"] or db.get("members",p["owner"])["disabled"]),"This listing is unavailable.",409)
    holds=[x for x in db.find("deals",product=p["id"]) if x["status"] not in TERMINAL+("Requested",)]
    days=[None]
    if p["kind"]=="Rent":
        require(r["start"]>=max(p["start"],str(today())) and r["end"]<=p["end"],"Choose available dates.",409)
        days=[str(date.fromisoformat(r["start"])+timedelta(days=i)) for i in range(r["days"])]
    for day in days:
        used=sum(x["qty"] for x in holds if not day or x["start"]<=day<=x["end"] or (x["end"]<str(today()) and x["status"] in ("Active","Disputed","Return pending")))
        require(p["qty"]>=r["qty"]+used,"Not enough units available for this request.",409)

def request_item(db,u,d):
    p=db.get("products",field(d,"product"))
    uid=u["id"]
    require(p and uid!=p["owner"])
    qty=number(d,"qty",1,10000)
    rent=p["kind"]=="Rent"
    start,end,days="","",1
    if rent:
        start,end=field(d,"start"),field(d,"end")
        days=dates(start,end)
        require(p["minimum"]<=days<=p["maximum"] and d.get("agree") is True,"Check rental duration and accept the terms.",400)
    offer=field(d,"offer",500,p["kind"]=="Exchange")
    r={k:p[k] for k in ("owner","name","kind","category","price","weight","value","condition","late")}
    r.update(product=p["id"],buyer=uid,qty=qty,offer=offer,start=start,end=end,days=days,photo=p["photos"][0],
        total=qty*rental_price(p["price"],days),deposit=qty*p["deposit"],depositState="Not held",payment="None",
        status="Requested",proofs={},events=[dict(action="Requested",by=uid,at=now())],issues=[])
    require(d.get("total")==r["total"] and d.get("deposit")==r["deposit"],"Price changed. Please refresh.",409)
    capacity(db,p,r)
    db.put("deals",r)
    notify(db,p["owner"],"New request for "+p["name"])
    return {"id":r["id"]}

def update(db,u,d):
    r=db.get("deals",field(d,"id"))
    require(r)
    uid=u["id"]
    owner,buyer=uid==r["owner"],uid==r["buyer"]
    act=field(d,"action")
    status=r["status"]
    rent=r["kind"]=="Rent"
    p=db.get("products",r["product"])
    def proof():
        photo=field(d,"photo",500)
        require(owns(db,uid,photo,True),"Add a condition photo first.",400)
        require(photo not in r["proofs"].values(),"Use a new photo.",400)
        r["proofs"][act]=photo
    def complete():
        if rent:
            r["depositState"]="Released in simulation" if r["deposit"] else "No deposit"
        else:
            p["qty"]-=r["qty"]
            db.put("products",p)
        return "Completed"
    if act=="Approve" and owner and status=="Requested":
        capacity(db,p,r)
        new="Approved" if rent or r["total"] else "Ready"
    elif act=="Reject" and status=="Requested" and owner:
        new="Rejected"
    elif act=="Cancel" and (owner or buyer) and status in ("Requested","Approved","Ready"):
        new="Cancelled"
        if r["payment"]=="Simulated":
            r.update(payment="Simulated refund",depositState="Released in simulation")
    elif act=="Simulate payment" and status=="Approved" and buyer:
        require(not rent or r["end"]>=str(today()),"Booking has expired. Cancel this request.",409)
        r.update(payment="Simulated",depositState="Held in simulation" if r["deposit"] else "No deposit")
        new="Ready"
    elif act=="Hand over" and owner and status=="Ready":
        if rent:
            require(r["start"]<=str(today())<=r["end"],"Handover must occur within the booked dates.",400)
            proof()
        new="Handover pending"
    elif act=="Confirm receipt" and buyer and status=="Handover pending":
        new="Active" if rent else complete()
    elif act=="Return" and buyer and status=="Active":
        proof()
        new="Return pending"
    elif act=="Confirm return" and owner and status=="Return pending":
        new=complete()
    elif act=="Report issue" and (buyer or owner) and status in ("Ready","Handover pending","Active","Return pending"):
        if d.get("photo"):
            proof()
        r["previous"]=status
        r["issues"].append(dict(text=field(d,"text",1200),by=uid,at=now()))
        new="Disputed"
    elif act=="Add evidence" and (buyer or owner) and status=="Disputed":
        if d.get("photo"):
            require(owns(db,uid,d["photo"],True))
            r["proofs"]["Evidence "+ident()[:6]]=d["photo"]
        r["issues"].append(dict(text=field(d,"text",1200),by=uid,at=now()))
        new="Disputed"
    elif act in ("Resume","Refund") and u["admin"] and not (buyer or owner) and status=="Disputed":
        r["issues"].append(dict(text=act+" · "+field(d,"text",1200),by=uid,at=now()))
        if act=="Resume":
            new=r["previous"]
        else:
            new="Cancelled"
            if r["payment"]=="Simulated":
                r.update(payment="Simulated refund",depositState="Released in simulation")
    else:
        raise Invalid("This action is unavailable for this account or status.",403)
    r["status"]=new
    r["events"].append(dict(action=act,by=uid,at=now()))
    db.put("deals",r)
    for who in (r["buyer"],r["owner"]):
        if who!=uid:
            notify(db,who,r["name"]+" · "+new)
