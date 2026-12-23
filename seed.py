from .storage import *
from .security import password_hash

def member(name,email,city,password,admin=False):
    return dict(name=name,email=email,city=city,password=password_hash(password),admin=admin,phone="",bio="",saved=[],emailOK=False,phoneOK=False,identity="None",disabled=False,notify=True)

def seed(db):
    for i,name in enumerate(["Aarav Sharma","Meera Kapoor","Kabir Singh","Naina Rao","Demo Admin"]):
        key=["aarav","meera","kabir","naina","admin"][i]
        row=member(name,key+"@sajha.test",list(CITIES)[i%3],"LocalDemo!26",key=="admin")
        db.put("members",dict(row,id=key,sample=True))
    items=[
        ("Mirrorless travel camera",0,"Rent",450,"Compact metal body with a fast prime lens, spare battery, charger and shoulder strap. Ideal for a weekend photo walk.",55000,0.6),
        ("Bouclé oak lounge chair",1,"Sell",6800,"Solid oak frame with cream bouclé upholstery. Light wear on the arms. Please arrange pickup with a vehicle.",14000,14),
        ("Sage city bicycle",4,"Rent",180,"Comfortable step-through frame with basket, bell and lock. Fits most adults. Please bring a helmet.",12000,15),
        ("Studio headphones",0,"Exchange",0,"Soft over-ear cushions and a travel pouch. Looking for a compact Bluetooth speaker in good condition.",8500,0.35),
        ("Vintage hardback collection",2,"Donate",0,"Four well-loved English classics. Complete pages with small notes in the margins. Take the set together.",1100,2.3),
        ("Leather weekender",3,"Sell",2400,"Roomy cabin-size bag with a lined interior and brass hardware. Minor marks on the bottom.",5900,1.6),
        ("Barista espresso machine",5,"Sell",7200,"Stainless steel espresso maker with steam wand. Recently descaled. Includes two filter baskets.",14500,5.8),
        ("Cordless drill kit",6,"Rent",160,"Two batteries, wood bits and a charger included. Please return the kit charged and clean.",4200,2),
        ("Handmade terracotta tile",7,"Donate",0,"Surplus unglazed floor tiles from a kitchen renovation. Each tile measures 15 × 15 cm. Collect as many as needed.",60,0.8),
        ("Potted rubber plant",8,"Exchange",0,"Healthy, established ficus in a stone planter. Happy to swap for a pothos or a few herbs.",900,3.5),
        ("Cream court sneakers",3,"Sell",1250,"Size UK 8. Worn indoors twice, freshly cleaned. Original box available.",3100,0.8),
        ("Acoustic guitar",8,"Rent",240,"Full-size steel string guitar with soft case, picks and tuner. Freshly restrung.",8300,2.2),
        ("Home cinema projector",0,"Rent",550,"HDMI projector for movie nights and presentations. Remote and cables included.",24000,3.1),
        ("Chrome dome lamp",1,"Sell",1850,"Reflective metal desk lamp with warm LED bulb and an inline switch.",4000,2.4),
        ("Tennis racket pair",4,"Rent",130,"Two lightweight rackets with fresh grips and a tube of balls. For recreational play.",3900,0.7),
        ("Walnut vinyl turntable",0,"Exchange",0,"Belt drive record player with built-in preamp. Would swap for a pair of bookshelf speakers.",18000,4.2)]
    for i,(name,cat,kind,price,description,value,weight) in enumerate(items,1):
        city=list(CITIES)[[0,1,0,2,0,3,1,0,0,4,5,1,0,2,0,3][i-1]]
        db.put("products",dict(id=str(i),owner=["meera","kabir","naina"][(i-1)%3],name=name,category=CATS[cat],
            kind=kind,price=price,description=description,value=value,weight=weight,city=city,
            area={"Greater Noida":"Pari Chowk","Noida":"Sector 62","New Delhi":"Hauz Khas","Gurugram":"Sector 43","Ghaziabad":"Indirapuram","Faridabad":"Sector 15"}[city],
            photos=[f"/grid{i}.webp",f"/alt{i}.webp"],condition=CONDITIONS[i%2],qty=36 if i==9 else 1,
            featured=i<=4,sample=True,hidden=False,deleted=False,deposit=price*4 if kind=="Rent" else 0,
            minimum=1,maximum=90,start=str(today()),end=str(today()+timedelta(days=365)),
            late="Contact the owner before the deadline. Extensions require mutual agreement. No automatic fees.",
            created=(datetime.now(timezone.utc)-timedelta(hours=(17-i)*6)).isoformat()))
