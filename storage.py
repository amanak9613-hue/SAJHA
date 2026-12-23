"""Storage selection. The portable preview always selects SQLite."""
import os, sqlite3, json, secrets
from contextlib import contextmanager
from datetime import datetime, timezone, date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv("SAJHA_DATA", ROOT / "instance"))
DATA.mkdir(parents=True, exist_ok=True)
ENGINE = os.getenv("DB_ENGINE", "sqlite").strip().lower()
if ENGINE not in {"postgres", "postgresql", "mysql", "sqlite"}:
    raise RuntimeError("DB_ENGINE must be postgresql, mysql or sqlite.")
MYSQL = ENGINE == "mysql"
POSTGRES = ENGINE in {"postgres", "postgresql"}
DB_LABEL = "PostgreSQL + PostGIS" if POSTGRES else "MySQL" if MYSQL else "SQLite"
DEMO = os.getenv("SAJHA_DEMO", "1") == "1"
TABLES = ("members","products","deals","messages","alerts","reports","reviews","uploads","challenges","sessions")
CATS = ["Electronics","Furniture","Books","Fashion","Sports Equipment","Home Appliances","Tools & Machinery","Construction Materials","Other"]
KINDS = ["Sell","Rent","Donate","Exchange"]
CONDITIONS = ["Like new","Good","Fair"]
CITIES = {"Greater Noida":[28.4744,77.5040],"Noida":[28.5355,77.3910],"New Delhi":[28.6139,77.2090],"Gurugram":[28.4595,77.0266],"Ghaziabad":[28.6692,77.4538],"Faridabad":[28.4089,77.3178]}

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def today():
    return datetime.now(timezone(timedelta(hours=5,minutes=30))).date()

def ident():
    return secrets.token_hex(12)

def connect():
    if POSTGRES:
        from .postgres import open_pg
        return open_pg()
    if MYSQL:
        import pymysql
        return pymysql.connect(host=os.getenv("DB_HOST","127.0.0.1"),port=int(os.getenv("DB_PORT","3306")),
            user=os.environ["DB_USER"],password=os.environ["DB_PASSWORD"],database=os.getenv("DB_NAME","sajha"),
            charset="utf8mb4",autocommit=False)
    return sqlite3.connect(DATA / "market.db",timeout=15)

class Store:
    def __init__(self,c):
        self.c = c
        self.outbox = []

    def sql(self,stmt,args=()):
        cur=self.c.cursor()
        cur.execute(stmt.replace("?","%s") if MYSQL else stmt,args)
        return cur

    def all(self,table):
        assert table in TABLES
        return [json.loads(row[0]) for row in self.sql(f"SELECT body FROM {table}").fetchall()]

    def find(self,table,**fields):
        return [r for r in self.all(table) if all(r.get(k)==v for k,v in fields.items())]

    def get(self,table,key):
        assert table in TABLES
        row=self.sql(f"SELECT body FROM {table} WHERE id=?",(key,)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self,table,obj):
        assert table in TABLES
        obj.setdefault("id",ident())
        obj.setdefault("created",now())
        body=json.dumps(obj,ensure_ascii=False)
        if self.get(table,obj["id"]):
            self.sql(f"UPDATE {table} SET body=? WHERE id=?",(body,obj["id"]))
        else:
            self.sql(f"INSERT INTO {table} (id,body) VALUES(?,?)",(obj["id"],body))
        return obj

    def remove(self,table,key):
        assert table in TABLES
        self.sql(f"DELETE FROM {table} WHERE id=?",(key,))

@contextmanager
def transaction(write=True):
    if POSTGRES:
        from .postgres import pg_transaction
        with pg_transaction(write) as db:
            yield db
        return
    con=connect()
    db=Store(con)
    try:
        if MYSQL:
            con.begin()
            if write:
                db.sql("SELECT id FROM sajha_lock WHERE id=1 FOR UPDATE").fetchall()
        else:
            db.sql("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def initialize():
    if POSTGRES:
        from .postgres import initialize_pg
        return initialize_pg()
    con=connect()
    db=Store(con)
    suffix=" ENGINE=InnoDB DEFAULT CHARSET=utf8mb4" if MYSQL else ""
    db.sql("CREATE TABLE IF NOT EXISTS sajha_lock (id INT PRIMARY KEY)"+suffix)
    db.sql(("INSERT IGNORE" if MYSQL else "INSERT OR IGNORE")+" INTO sajha_lock (id) VALUES(1)")
    for table in TABLES:
        db.sql(f"CREATE TABLE IF NOT EXISTS {table} (id VARCHAR(96) PRIMARY KEY, body "+("JSON" if MYSQL else "TEXT")+" NOT NULL)"+suffix)
    con.commit()
    con.close()
    if DEMO:
        from .seed import seed
        with transaction() as db:
            if not db.all("members"):
                seed(db)
