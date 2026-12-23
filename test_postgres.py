"""Run as a script against a local demo database. Each test uses its own schema."""
import os
import secrets
import unittest
from unittest.mock import patch

if __name__=='__main__':
    if os.getenv('DB_ENGINE')!='postgresql' or os.getenv('SAJHA_DEMO')!='1':
        raise SystemExit('Set DB_ENGINE=postgresql and SAJHA_DEMO=1 in a dedicated test environment.')
    os.environ.update(SAJHA_PG_TEST_RUNNER='1',SAJHA_SEED='1',JWT_SECRET=secrets.token_hex(48))
    os.environ.pop('CLOUDINARY_URL',None)
    import psycopg
    from psycopg import sql
    import test_sajha as base
    from server import postgres as pg
    from server.storage import CITIES,transaction,initialize
    from server.security import Invalid
    if not base.POSTGRES:
        raise RuntimeError("Expected a PostgreSQL test.")
    connect=pg.open_pg

    class PostgresSuite(base.TestMarketplace):
        def setUp(self):
            schema=sql.Identifier('sajha_test_'+secrets.token_hex(10))
            with connect() as conn:
                conn.execute(sql.SQL('CREATE SCHEMA {}').format(schema))
            def cleanup():
                with connect() as conn:
                    conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(schema))
            self.addCleanup(cleanup)
            def isolated():
                conn=connect()
                conn.execute(sql.SQL('SET search_path TO {},public').format(schema))
                conn.commit()
                return conn
            swap=patch.object(pg,'open_pg',isolated)
            swap.start()
            self.addCleanup(swap.stop)
            super().setUp()

        def photo(self,user,proof=True):
            import io,base64
            from PIL import Image
            buf=io.BytesIO()
            Image.new('RGB',(8,8)).save(buf,'JPEG')
            return self.post(user,'upload',{'data':base64.b64encode(buf.getvalue()).decode(),'proof':proof})['url']

        def test_http(self):
            from app import app
            client=app.test_client()
            self.assertEqual(client.get('/api/state').json['db'],'PostgreSQL + PostGIS')
            headers={'X-Sajha':'1'}
            res=client.post('/api/auth/login',json={'email':'aarav@sajha.test','password':'LocalDemo!26'},headers=headers)
            self.assertEqual(res.status_code,200)
            self.assertIn('sajha_pg=',res.headers['Set-Cookie'])
            self.assertIn('HttpOnly',res.headers['Set-Cookie'])
            self.assertNotIn('token',res.json)
            self.assertEqual(client.get('/api/state').json['me']['id'],'aarav')
            self.assertEqual(client.post('/api/auth/logout',json={},headers=headers).status_code,200)
            self.assertIsNone(client.get('/api/state').json['me'])

        def test_distance(self):
            initialize()
            lat,lng=CITIES['Greater Noida']
            def search(meters):
                rows=self.post('','nearby',dict(lat=lat,lng=lng,meters=meters))['matches']
                self.assertEqual([r['meters'] for r in rows],sorted(r['meters'] for r in rows))
                return {r['id']:r for r in rows}
            self.assertEqual(search(2000)['1']['source'],'city')
            self.assertNotIn('2',search(2000))
            self.assertIn('2',search(50000))
            with transaction() as db:
                p=db.get('products','2')
                pg.pickup(p,dict(lat=lat,lng=lng))
                db.put('products',p)
            self.assertEqual(search(2000)['2']['source'],'pickup')
            self.post('admin','admin',dict(id='2',action='moderate'))
            self.assertNotIn('2',search(2000))

        def test_capacity_trigger(self):
            a=self.deal()
            b=self.deal('kabir')
            self.move('meera',a,'Approve')
            with self.assertRaises(Invalid) as err:
                with transaction() as db:
                    db.c.execute("UPDATE deals SET status='Approved' WHERE id=%s",(b,))
            self.assertEqual(err.exception.status,409)
            self.move('meera',a,'Cancel')
            self.move('meera',b,'Approve')

    unittest.main(verbosity=2)
