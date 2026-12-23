"""PostgreSQL repository. Application objects keep the portable demo's API shape."""
import json
import os
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from .storage import TABLES, DEMO, ident, now
from .security import Invalid
from .nearby import pickup

# Only these constant identifiers can appear in generated SQL. Extra fields
# include photos, saved IDs, rental snapshots, proof links and event history.
FIELDS = {
    'members': 'email name password city phone admin disabled emailOK phoneOK identity notify bio',
    'products': 'owner name description category kind condition city area qty price deposit start end minimum maximum hidden deleted featured lat lng point_source',
    'deals': 'product owner buyer kind qty start end status total deposit payment depositState',
    'messages': 'sender recipient text',
    'alerts': 'user read text link',
    'reports': 'product user text open',
    'reviews': 'deal user target rating text',
    'uploads': 'owner url proof',
    'challenges': 'target code sent attempts simulated',
    'sessions': 'user expires',
}
COLUMNS = {k: ['id','created',*v.split()] for k,v in FIELDS.items()}

def open_pg():
    import psycopg
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise RuntimeError("PostgreSQL needs DATABASE_URL. No SQLite fallback.")
    return psycopg.connect(dsn, connect_timeout=6, application_name="sajha",
                           options="-c timezone=UTC -c lock_timeout=8000 -c statement_timeout=25000")

def columns(table):
    if table not in TABLES:
        raise ValueError("Invalid table")
    return ','.join('"' + key + '"' for key in [*COLUMNS[table], 'extra'])

def pack(table, obj):
    keys = COLUMNS[table]
    data = dict(obj)
    if table=='products' and 'point_source' not in data:
        pickup(data,{})
    values = [data.pop(key,None) for key in keys]
    for i,key in enumerate(keys):
        if key in ('start','end') and not values[i]:
            values[i]=None
    return [*values, json.dumps(data,ensure_ascii=False)]

def unpack(table,row):
    extra=row[-1]
    data=json.loads(extra) if isinstance(extra,str) else dict(extra)
    for key,value in zip(COLUMNS[table], row):
        if isinstance(value,(date,datetime)):
            value=value.isoformat()
        if value is not None:
            data[key]=value
        elif table=='deals' and key in ('start','end'):
            data[key]=''
    return data

class PGStore:
    def __init__(self,conn,write):
        self.c=conn
        self.write=write
        self.outbox=[]

    def all(self,table):
        return self.find(table)

    def find(self,table,**fields):
        sql=f'SELECT {columns(table)} FROM {table}'
        if fields:
            if not fields.keys() <= set(COLUMNS[table]):
                raise ValueError("Invalid search field")
            sql+=' WHERE '+' AND '.join(f'"{key}"=%s' for key in fields)
        # Lock individual mutable rows, never a global market lock. The product
        # lock is acquired before a fresh READ COMMITTED capacity query.
        if self.write and ('id' in fields or 'email' in fields) and table not in ('sessions','uploads'):
            sql+=' FOR NO KEY UPDATE'
        return [unpack(table,row) for row in self.c.execute(sql,tuple(fields.values())).fetchall()]

    def get(self,table,key):
        return next(iter(self.find(table,id=key)),None)

    def put(self,table,obj):
        names=columns(table)
        obj.setdefault("id",ident())
        obj.setdefault("created",now())
        args=pack(table,obj)
        values=','.join(['%s']*(len(args)-1)+['%s::jsonb'])
        updates=','.join(f'{name}=EXCLUDED.{name}' for name in names.split(',')[1:])
        self.c.execute(f'INSERT INTO {table} ({names}) VALUES ({values}) '
                       f'ON CONFLICT (id) DO UPDATE SET {updates}',args)
        return obj

    def remove(self,table,key):
        if table not in TABLES:
            raise ValueError("Invalid table")
        self.c.execute(f'DELETE FROM {table} WHERE id=%s',(key,))

    def nearby(self,lat,lng,meters):
        sql="""
          WITH origin AS (SELECT ST_SetSRID(ST_MakePoint(%s::float8,%s::float8),4326)::geography AS pt)
          SELECT p.id,ST_Distance(p.pickup,origin.pt),p.point_source
          FROM products p JOIN members m ON m.id=p.owner CROSS JOIN origin
          WHERE NOT p.deleted AND NOT p.hidden AND NOT m.disabled AND p.qty>0
            AND ST_DWithin(p.pickup,origin.pt,%s::float8)
          ORDER BY 2,p.id
        """
        return [{"id":key,"meters":round(distance),"source":source}
                for key,distance,source in self.c.execute(sql,(lng,lat,meters)).fetchall()]

@contextmanager
def pg_transaction(write=True):
    import psycopg
    try:
        with open_pg() as conn:
            conn.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED" if write else
                         "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            yield PGStore(conn,write)
    except (psycopg.IntegrityError, psycopg.errors.DeadlockDetected, psycopg.errors.LockNotAvailable,
            psycopg.errors.SerializationFailure) as exc:
        raise Invalid("Record or availability changed. Refresh and try again.",409) from exc

def initialize_pg():
    from .seed import seed
    with pg_transaction() as db:
        # Startup only. One initializer per database at a time.
        db.c.execute("SELECT pg_advisory_xact_lock(173094842)")
        db.c.execute("SELECT postgis_version()")
        db.c.execute("CREATE TABLE IF NOT EXISTS sajha_schema(version int PRIMARY KEY, demo boolean NOT NULL)")
        meta=db.c.execute("SELECT version,demo FROM sajha_schema").fetchone()
        if meta is None:
            db.c.execute(Path(__file__).with_suffix('.sql').read_text('utf8'))
            db.c.execute("INSERT INTO sajha_schema VALUES (1,%s)",(DEMO,))
            if DEMO and os.getenv('SAJHA_SEED','1')=='1':
                seed(db)
        elif meta!=(1,DEMO):
            raise RuntimeError("Incompatible schema or demo mode. Choose a separate SAJHA database.")
