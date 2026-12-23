import os,tempfile,unittest,threading,http.client,base64,concurrent.futures
tmp=tempfile.TemporaryDirectory()
os.environ["SAJHA_DATA"]=tmp.name
if __name__=="__main__" or os.getenv("SAJHA_PG_TEST_RUNNER")!="1":
    from preview import Loopback,Handler
from server.api import *
from server.orders import rental_price

class TestMarketplace(unittest.TestCase):
    def setUp(self):
        initialize()
        self.tokens={}
        for user in ["aarav","meera","kabir","admin","naina"]:
            self.tokens[user]=dispatch("POST","auth/login",dict(email=user+"@sajha.test",password="LocalDemo!26"),"")["token"]

    def tearDown(self):
        (DATA/"market.db").unlink(missing_ok=True)

    def post(self,user,path,d,method="POST"):
        return dispatch(method,path,d,self.tokens.get(user,""))

    def state(self,user):
        return self.post(user,"state",{},"GET")

    def deal(self,user="aarav",product="1",**kwargs):
        data=dict(product=product,qty=1,total=450,deposit=1800,start=str(today()),end=str(today()),agree=True)
        data.update(kwargs)
        return self.post(user,"requests",data)["id"]

    def move(self,user,key,act,**kwargs):
        self.post(user,"transition",dict(id=key,action=act,**kwargs))

    def photo(self,user,proof=True):
        raw=base64.b64decode("/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/wAALCAABAAEBAREA/8QAFAABAAAAAAAAAAAAAAAAAAAACP/EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAD8APwD/2Q==")
        return self.post(user,"upload",dict(proof=proof,data=base64.b64encode(raw).decode()))["url"]

    def test_price_and_dates(self):
        self.assertEqual([rental_price(100,n) for n in [1,7,30,38]],[100,600,2100,2800])
        for args in [dict(total=0),dict(agree=False),dict(qty=-1),dict(deposit=1),dict(start="2020-01-01")]:
            with self.assertRaises(Invalid):
                self.deal(**args)
        with self.assertRaises(Invalid):
            self.deal("meera")

    def test_return_history_and_privacy(self):
        key=self.deal()
        self.assertEqual(self.state("kabir")["deals"],[])
        with self.assertRaises(Invalid):
            self.move("aarav",key,"Approve")
        self.move("meera",key,"Approve")
        self.move("aarav",key,"Simulate payment")
        with self.assertRaises(Invalid):
            self.move("meera",key,"Hand over")
        photo=self.photo("meera")
        self.move("meera",key,"Hand over",photo=photo)
        with self.assertRaises(Invalid):
            read_photo(photo[7:],self.tokens["kabir"])
        self.assertTrue(read_photo(photo[7:],self.tokens["aarav"]))
        self.move("aarav",key,"Confirm receipt")
        self.move("aarav",key,"Return",photo=self.photo("aarav"))
        self.move("meera",key,"Confirm return")
        state=self.state("aarav")
        self.assertEqual(state["deals"][0]["depositState"],"Released in simulation")
        self.assertEqual(len(state["deals"][0]["events"]),7)
        self.assertEqual(len(state["impact"]),1)
        self.post("aarav","reviews",dict(id=key,text="Great",rating=5))
        with self.assertRaises(Invalid):
            self.post("aarav","reviews",dict(id=key,text="Second",rating=5))
        self.deal()

    def test_dispute_freeze_refund(self):
        key=self.deal()
        self.move("meera",key,"Approve")
        self.move("aarav",key,"Simulate payment")
        self.move("meera",key,"Report issue",text="Condition mismatch")
        self.move("aarav",key,"Add evidence",text="See photo",photo=self.photo("aarav"))
        with self.assertRaises(Invalid):
            self.move("meera",key,"Refund",text="No")
        self.assertEqual(self.state("meera")["deals"][0]["depositState"],"Held in simulation")
        self.move("admin",key,"Refund",text="Pickup not completed.")
        self.assertEqual(self.state("aarav")["deals"][0]["payment"],"Simulated refund")

    def test_racing_owners(self):
        keys=[self.deal("aarav"),self.deal("kabir")]
        def approve(k):
            try:
                self.move("meera",k,"Approve")
                return True
            except Invalid:
                return False
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(approve,keys)),1)
        self.assertEqual(len(self.state("admin")["holds"]),1)

    def test_other_types(self):
        for item,owner,total in [("2","kabir",6800),("4","meera",0),("5","kabir",0)]:
            k=self.deal(product=item,total=total,deposit=0,offer="Books")
            self.move(owner,k,"Approve")
            if total:
                self.move("aarav",k,"Simulate payment")
            self.move(owner,k,"Hand over")
            self.move("aarav",k,"Confirm receipt")
            with self.assertRaises(Invalid):
                self.deal(product=item,total=total,deposit=0,offer="Books")
        self.assertEqual(len(self.state("aarav")["impact"]),3)

    def test_listing_and_moderation(self):
        d=dict(photos=[self.photo("aarav",False)],name="Lens",description="Lens and case",category=CATS[0],condition="Good",kind="Sell",qty=2,price=2000,value=4000,grams=300,city="Noida",area="Sector 15")
        key=self.post("aarav","products",d)["id"]
        d.update(id=key,price=1800)
        self.post("aarav","products",d,"PUT")
        with self.assertRaises(Invalid):
            self.post("kabir","products",d,"DELETE")
        self.post("kabir","reports",dict(id=key,text="Check this"))
        with self.assertRaises(Invalid):
            self.post("kabir","admin",dict(action="moderate",id=key))
        self.post("admin","admin",dict(action="moderate",id=key))
        self.assertFalse(any(p["id"]==key for p in self.state("kabir")["products"]))
        self.post("aarav","products",d,"DELETE")

    def test_demo_auth(self):
        d=dict(email="tester@example.test",password="Testing234!",city="Noida",name="Tester")
        self.tokens["new"]=self.post("","auth/signup",d)["token"]
        for purpose in ["email","reset"]:
            challenge=dict(purpose=purpose,email=d["email"])
            code=self.post("new","auth/code",challenge)["demoCode"]
            self.post("new","auth/verify",dict(**challenge,code=code,password="TestingNew!"))
            if purpose=="email":
                self.assertFalse(self.state("new")["me"]["emailOK"])
        self.assertIsNone(self.state("new")["me"])
        with self.assertRaises(Invalid):
            self.post("","auth/login",d)

    def test_messages_and_saved(self):
        self.post("aarav","messages",dict(recipient="meera",text="When can we meet?"))
        self.assertEqual(len(self.state("meera")["alerts"]),1)
        self.assertEqual(len(self.state("admin")["messages"]),0)
        self.post("meera","read",{})
        self.assertTrue(self.state("meera")["alerts"][0]["read"])
        self.post("aarav","saved",dict(id="3"))
        self.assertEqual(self.state("aarav")["me"]["saved"],["3"])

    def test_http(self):
        with Loopback(("127.0.0.1",0),Handler) as srv:
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            c=http.client.HTTPConnection(*srv.server_address,timeout=5)
            for path in ["/","/api/state","/scene.webp","/SAJHA.svg"]:
                c.request("GET",path)
                res=c.getresponse()
                self.assertEqual(res.status,200)
                self.assertTrue(res.read())
            c.request("POST","/api/auth/login",json.dumps(dict(email="aarav@sajha.test",password="LocalDemo!26")),{"X-Sajha":"1","Content-Type":"application/json"})
            res=c.getresponse()
            self.assertEqual(res.status,200)
            self.assertIn("HttpOnly",res.getheader("Set-Cookie"))
            self.assertNotIn("token",res.read().decode())
            srv.shutdown()

if __name__=="__main__":
    unittest.main(verbosity=2)
