import smtplib, ssl, io, logging, binascii
from email.message import EmailMessage
from .security import *

def deliver(target,text,sms=False):
    try:
        if sms:
            import requests
            sid=os.environ["TWILIO_ACCOUNT_SID"]
            requests.post("https://api.twilio.com/2010-04-01/Accounts/"+sid+"/Messages.json",
                data={"Body":text,"From":os.environ["TWILIO_FROM"],"To":target},
                auth=(sid,os.environ["TWILIO_AUTH_TOKEN"]),timeout=10).raise_for_status()
        else:
            msg=EmailMessage()
            msg["From"]=os.environ["MAIL_FROM"]
            msg["To"]=target
            msg["Subject"]="SAJHA · Account update"
            msg.set_content(text)
            with smtplib.SMTP(os.environ["SMTP_HOST"],int(os.getenv("SMTP_PORT","587")),timeout=10) as s:
                s.starttls(context=ssl.create_default_context())
                s.login(os.environ["SMTP_USER"],os.environ["SMTP_PASSWORD"])
                s.send_message(msg)
    except Exception:
        raise Invalid("Delivery unavailable. Check provider configuration.",503) from None

def notify(db,uid,text,link="/activity"):
    db.put("alerts",dict(user=uid,text=text,link=link,read=False))
    recipient=db.get("members",uid)
    if not DEMO and recipient["notify"] and recipient["emailOK"] and os.getenv("SMTP_HOST"):
        db.outbox.append((recipient["email"],text))

def upload(db,u,d):
    try:
        raw=base64.b64decode(field(d,"data",5500000),validate=True)
        if not raw.startswith(b"\xff\xd8\xff") or not raw.endswith(b"\xff\xd9"):
            raise ValueError()
        try:
            from PIL import Image
            im=Image.open(io.BytesIO(raw))
            if im.format!="JPEG" or max(im.size)>2200:
                raise ValueError()
            out=io.BytesIO()
            im.convert("RGB").save(out,"JPEG",quality=90)
            raw=out.getvalue()
        except ImportError:
            require(DEMO)
    except (ValueError,OSError,binascii.Error):
        raise Invalid("Use a valid JPEG photo up to 4 MB.")
    key=ident()
    proof=d.get("proof") is True
    if not proof and os.getenv("CLOUDINARY_URL"):
        import cloudinary.uploader
        url=cloudinary.uploader.upload(io.BytesIO(raw),folder="sajha",public_id=key,resource_type="image")["secure_url"]
    else:
        (DATA/(key+".jpg")).write_bytes(raw)
        url="/media/"+key
    db.put("uploads",dict(id=key,owner=u["id"],url=url,proof=proof))
    return {"url":url}

def read_photo(key,token):
    with transaction(False) as db:
        row=db.get("uploads",key)
        require(row,"Image unavailable.",404)
        if row["proof"]:
            u=current(db,token)
            require(u and (u["admin"] or u["id"]==row["owner"] or any(u["id"] in (x["owner"],x["buyer"]) and row["url"] in x["proofs"].values() for x in db.all("deals"))))
        return (DATA/(row["id"]+".jpg")).read_bytes()

def owns(db,uid,url,proof=False):
    return any(row["url"]==url and row["owner"]==uid and row["proof"]==proof for row in db.all("uploads"))

class RazorpayAdapter:
    """Separate integration boundary. No live route calls this adapter."""
    def __init__(self):
        import razorpay
        self.client=razorpay.Client(auth=(os.environ["RAZORPAY_KEY_ID"],os.environ["RAZORPAY_KEY_SECRET"]))

    def order(self,deal):
        return self.client.order.create({"receipt":deal["id"],"currency":"INR","amount":100*(deal["total"]+deal["deposit"])})

    def verify(self,order_id,payment_id,signature,expected_paise):
        self.client.utility.verify_payment_signature(dict(razorpay_order_id=order_id,razorpay_payment_id=payment_id,razorpay_signature=signature))
        p=self.client.payment.fetch(payment_id)
        return p["order_id"]==order_id and p["status"]=="captured" and p["currency"]=="INR" and p["amount"]==expected_paise
