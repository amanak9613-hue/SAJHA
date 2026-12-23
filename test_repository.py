"""Offline tests of the PostgreSQL adapter. These do not run a database server."""
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import Mock

tmp = tempfile.TemporaryDirectory()
os.environ.update(SAJHA_DATA=tmp.name, DB_ENGINE="sqlite", SAJHA_DEMO="1")
from server.postgres import PGStore, COLUMNS, pack, unpack, columns
from server.storage import CITIES, TABLES
from server.seed import seed
from server.nearby import Invalid, nearby, pickup


class RepositoryChecks(unittest.TestCase):
    def test_schema_fields(self):
        sql = Path(__file__).with_name("server").joinpath("postgres.sql").read_text("utf8")
        self.assertEqual(set(TABLES), set(COLUMNS))
        for name, fields in COLUMNS.items():
            ddl = sql.split("CREATE TABLE "+name+" (")[1].split("\n);")[0]
            for field in fields+["extra"]:
                self.assertRegex(ddl, r'(?m)(?:^|,)\s*"?'+field+r'"?\s+(?:boolean|integer|text|bigint|double|jsonb|date|timestamptz)\b')
        self.assertRaises(ValueError, columns, "unknown")

    def test_seed_roundtrip(self):
        collector = Mock()
        seed(collector)
        self.assertEqual(collector.put.call_count, 21)
        for call in collector.put.call_args_list:
            table, data = call.args
            mapped = unpack(table, pack(table, data))
            self.assertEqual({key:mapped[key] for key in data}, data)
            if table == "products":
                self.assertEqual(mapped["point_source"], "city")

    def test_deal_dates(self):
        for start, end in [("", ""), ("2027-01-03", "2027-01-06")]:
            deal = dict(id='a', product='p', start=start, end=end, total=123, proofs={'a':'b'}, events=[{'action':'Approve'}])
            row = pack("deals", deal)
            if start:
                for field in ("start", "end"):
                    row[COLUMNS["deals"].index(field)] = date.fromisoformat(deal[field])
            self.assertEqual(unpack("deals", row), deal)

    def test_pickup_and_fallback(self):
        item = {"city":"Noida"}
        pickup(item, dict(lat=28.52874, lng=77.43845))
        self.assertEqual((item["lat"], item["lng"], item["point_source"]), (28.529,77.438,"pickup"))
        pickup(item, {})
        self.assertEqual([item["lat"],item["lng"]], CITIES["Noida"])
        item["city"]="Unknown"
        pickup(item, {})
        self.assertEqual(item, {"city":"Unknown"})

    def test_search_bounds(self):
        for lat,lng,meters in [(91,0,500),(0,-181,500),(True,0,500),('NaN',0,500),(0,'inf',500),(None,0,500),(0,0,-1),(0,0,100001)]:
            with self.assertRaises(Invalid):
                nearby(None, dict(lat=lat,lng=lng,meters=meters))

    def test_postgis_parameters(self):
        conn = Mock()
        conn.execute.return_value.fetchall.return_value = [('a',1529.6,'pickup')]
        matches = nearby(PGStore(conn,False), dict(lat=28,lng=77,meters=2000))["matches"]
        self.assertEqual(matches[0]["meters"], 1530)
        query, params = conn.execute.call_args.args
        self.assertEqual(params, (77,28,2000))
        for term in ("ST_DWithin","ST_Distance","NOT p.deleted","NOT p.hidden","NOT m.disabled","p.qty>0"):
            self.assertIn(term, query)

    def test_lock_scope(self):
        conn = Mock()
        conn.execute.return_value.fetchall.return_value = []
        db = PGStore(conn, True)
        db.get("products", "1")
        self.assertIn("FOR NO KEY UPDATE",conn.execute.call_args.args[0])
        db.find("deals",product="1")
        self.assertNotIn("FOR NO KEY UPDATE",conn.execute.call_args.args[0])
        self.assertEqual(conn.execute.call_args.args[1],("1",))


if __name__=="__main__":
    unittest.main(verbosity=2)
