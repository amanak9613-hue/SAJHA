-- Version 1. Run in a dedicated SAJHA database with PostGIS installed in public.
CREATE TABLE members (
 id text PRIMARY KEY, created timestamptz NOT NULL, email text NOT NULL UNIQUE,
 name text NOT NULL, password text NOT NULL, city text NOT NULL, phone text NOT NULL,
 admin boolean NOT NULL, disabled boolean NOT NULL, "emailOK" boolean NOT NULL,
 "phoneOK" boolean NOT NULL, identity text NOT NULL, notify boolean NOT NULL,
 bio text NOT NULL, extra jsonb NOT NULL,
 CHECK(email=lower(email))
);
CREATE TABLE products (
 id text PRIMARY KEY, created timestamptz NOT NULL, owner text NOT NULL REFERENCES members,
 name text NOT NULL, description text NOT NULL, category text NOT NULL,
 kind text NOT NULL CHECK(kind IN ('Rent','Sell','Exchange','Donate')),
 condition text NOT NULL, city text NOT NULL, area text NOT NULL,
 qty integer NOT NULL CHECK(qty BETWEEN 0 AND 10000),
 price bigint NOT NULL CHECK(price>=0), deposit bigint NOT NULL CHECK(deposit>=0),
 "start" date, "end" date, minimum integer, maximum integer,
 hidden boolean NOT NULL, deleted boolean NOT NULL, featured boolean NOT NULL,
 lat double precision CHECK(lat BETWEEN -90 AND 90),
 lng double precision CHECK(lng BETWEEN -180 AND 180),
 point_source text CHECK(point_source IN ('city','pickup')),
 pickup geography(Point,4326) GENERATED ALWAYS AS
    (ST_SetSRID(ST_MakePoint(lng,lat),4326)::geography) STORED,
 extra jsonb NOT NULL, UNIQUE(id,owner),
 CHECK((lat IS NULL)=(lng IS NULL) AND (lat IS NULL)=(point_source IS NULL)),
 CHECK(kind<>'Rent' OR ("start" IS NOT NULL AND "end" IS NOT NULL AND "end">="start"
   AND minimum IS NOT NULL AND maximum IS NOT NULL AND minimum>=1 AND maximum>=minimum))
);
CREATE INDEX products_pickup ON products USING gist(pickup);
CREATE INDEX products_filter ON products(city,category,kind,price) WHERE NOT deleted AND NOT hidden;
CREATE INDEX products_owner ON products(owner);
CREATE TABLE deals (
 id text PRIMARY KEY, created timestamptz NOT NULL, product text NOT NULL,
 owner text NOT NULL, buyer text NOT NULL REFERENCES members,
 kind text NOT NULL, qty integer NOT NULL CHECK(qty>0),
 "start" date, "end" date, status text NOT NULL,
 total bigint NOT NULL CHECK(total>=0), deposit bigint NOT NULL CHECK(deposit>=0),
 payment text NOT NULL, "depositState" text NOT NULL, extra jsonb NOT NULL,
 FOREIGN KEY(product,owner) REFERENCES products(id,owner),
 CHECK(owner<>buyer),
 CHECK((kind='Rent' AND "start" IS NOT NULL AND "end" IS NOT NULL AND "end"-"start" BETWEEN 0 AND 364)
    OR (kind<>'Rent' AND "start" IS NULL AND "end" IS NULL))
);
CREATE INDEX deals_product ON deals(product,status);
CREATE INDEX deals_buyer ON deals(buyer,created DESC);
CREATE INDEX deals_owner ON deals(owner,created DESC);
CREATE TABLE messages (
 id text PRIMARY KEY, created timestamptz NOT NULL, sender text NOT NULL REFERENCES members,
 recipient text NOT NULL REFERENCES members, text text NOT NULL, extra jsonb NOT NULL,
 CHECK(sender<>recipient)
);
CREATE INDEX messages_sender ON messages(sender,created);
CREATE INDEX messages_inbox ON messages(recipient,created);
CREATE TABLE alerts (
 id text PRIMARY KEY, created timestamptz NOT NULL, "user" text NOT NULL REFERENCES members,
 "read" boolean NOT NULL, text text NOT NULL, link text NOT NULL, extra jsonb NOT NULL
);
CREATE INDEX alerts_inbox ON alerts("user","read",created);
CREATE TABLE reports (
 id text PRIMARY KEY,created timestamptz NOT NULL,product text NOT NULL REFERENCES products,
 "user" text NOT NULL REFERENCES members, text text NOT NULL, open boolean NOT NULL, extra jsonb NOT NULL
);
CREATE TABLE reviews (
 id text PRIMARY KEY, created timestamptz NOT NULL, deal text NOT NULL REFERENCES deals,
 "user" text NOT NULL REFERENCES members, target text NOT NULL REFERENCES members,
 rating integer NOT NULL CHECK(rating BETWEEN 1 AND 5),text text NOT NULL,extra jsonb NOT NULL,
 UNIQUE(deal,"user")
);
CREATE INDEX reviews_member ON reviews(target);
CREATE TABLE uploads (
 id text PRIMARY KEY,created timestamptz NOT NULL, owner text NOT NULL REFERENCES members,
 url text NOT NULL UNIQUE, proof boolean NOT NULL, extra jsonb NOT NULL
);
CREATE TABLE challenges (
 id text PRIMARY KEY, created timestamptz NOT NULL, target text NOT NULL, code text NOT NULL,
 sent double precision NOT NULL, attempts integer NOT NULL, simulated boolean NOT NULL, extra jsonb NOT NULL
);
CREATE TABLE sessions (
 id text PRIMARY KEY,created timestamptz NOT NULL,"user" text NOT NULL REFERENCES members,
 expires bigint NOT NULL, extra jsonb NOT NULL
);
CREATE INDEX sessions_member ON sessions("user");

-- Backstop for direct or concurrent writes. Count units per inclusive day,
-- not the sum of all reservations anywhere within a requested interval.
CREATE FUNCTION enforce_capacity() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
 stock integer;
 listing_kind text;
 peak bigint;
BEGIN
 IF NEW.status NOT IN ('Requested','Cancelled','Rejected','Completed') THEN
   SELECT qty,kind INTO stock,listing_kind FROM products WHERE id=NEW.product FOR NO KEY UPDATE;
   IF NEW.kind<>listing_kind THEN
     RAISE EXCEPTION 'Listing type mismatch' USING ERRCODE='23514';
   END IF;
   IF NEW.kind='Rent' THEN
     SELECT max(units) INTO peak FROM (
       SELECT sum(d.qty) AS units
       FROM generate_series(0, NEW."end"-NEW."start") AS day_index(i)
       JOIN deals d ON NEW."start"+day_index.i BETWEEN d."start" AND d."end"
       WHERE d.product=NEW.product AND d.id<>NEW.id
         AND d.status NOT IN ('Requested','Cancelled','Rejected','Completed')
       GROUP BY day_index.i
     ) AS daily;
   ELSE
     SELECT sum(qty) INTO peak FROM deals WHERE product=NEW.product AND id<>NEW.id
       AND status NOT IN ('Requested','Cancelled','Rejected','Completed');
   END IF;
   IF coalesce(peak,0)+NEW.qty>stock THEN
     RAISE EXCEPTION 'Insufficient stock' USING ERRCODE='23514';
   END IF;
 END IF;
 RETURN NEW;
END;
$$;
CREATE TRIGGER deals_capacity BEFORE INSERT OR UPDATE ON deals
 FOR EACH ROW EXECUTE FUNCTION enforce_capacity();
