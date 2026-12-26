-- Create the actors table if it does not exist, preserving stored rows on restart.
CREATE TABLE IF NOT EXISTS actors(id text primary key,role text,lat double precision,lng double precision,seen double precision,capacity integer);
-- Create the geo lookup index to accelerate the associated filters.
CREATE INDEX IF NOT EXISTS geo ON actors(role,lat,lng);
-- Create the orders table if it does not exist, preserving stored rows on restart.
CREATE TABLE IF NOT EXISTS orders(id text primary key,customer text,restaurant text,rider text,total bigint,status text,paid integer,lat double precision,lng double precision,idem text,fingerprint text,updated double precision,unique(customer,idem));
-- Create the load_idx lookup index to accelerate the associated filters.
CREATE INDEX IF NOT EXISTS load_idx ON orders(rider,status);
-- Create the payments table if it does not exist, preserving stored rows on restart.
CREATE TABLE IF NOT EXISTS payments(id text primary key,order_id text unique);
-- Create the jobs table if it does not exist, preserving stored rows on restart.
CREATE TABLE IF NOT EXISTS jobs(order_id text primary key,due double precision);
-- Create the schedule lookup index to accelerate the associated filters.
CREATE INDEX IF NOT EXISTS schedule ON jobs(due);
-- Create the offers table if it does not exist, preserving stored rows on restart.
CREATE TABLE IF NOT EXISTS offers(offer_id text primary key,order_id text,rider text,deadline double precision,state text);
-- Enforce one active offer per order in the database itself, even across competing transactions.
CREATE UNIQUE INDEX IF NOT EXISTS single_offer ON offers(order_id) WHERE state IN ('OPEN','WON');
-- Create the inbox lookup index to accelerate the associated filters.
CREATE INDEX IF NOT EXISTS inbox ON offers(rider,state,deadline);
-- Create the history lookup index to accelerate the associated filters.
CREATE INDEX IF NOT EXISTS history ON offers(order_id,deadline);
-- Create the replay table if it does not exist, preserving stored rows on restart.
CREATE TABLE IF NOT EXISTS replay(order_id text NOT NULL, seq integer NOT NULL, at_time double precision NOT NULL, kind text NOT NULL, detail text NOT NULL, PRIMARY KEY(order_id,seq));
