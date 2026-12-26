# Document this module or function without affecting the business logic.
"""One transaction per operation. SQLite locally, pooled Postgres in hosting."""

# Load os, sqlite3, math, uuid, time for the operations in this module.
import os, sqlite3, math, uuid, time
# Import contextmanager from contextlib for use by this module.
from contextlib import contextmanager
# Import load_dotenv from dotenv for use by this module.
from dotenv import load_dotenv

# Read local configuration from .env without overriding supplied environment variables.
load_dotenv()
# Read configuration for url from its environment variable, using the shown fallback.
url = os.getenv("DATABASE_URL")
# Set the database or test thread pool to None.
pool = None
# Enter this branch only if url is true.
if url:
    # Import ConnectionPool from psycopg_pool for use by this module.
    from psycopg_pool import ConnectionPool
    # Import dict_row from psycopg.rows for use by this module.
    from psycopg.rows import dict_row

    # Set the database or test thread pool to ConnectionPool(url, min_size=1, max_size=8, kwargs={'row_factory': dict_row}, open=False).
    pool = ConnectionPool(
        # Supply kwargs={'row_factory': dict_row} as part of the expression above.
        url, min_size=1, max_size=8, kwargs={"row_factory": dict_row}, open=False
    # Close the multiline expression begun above.
    )


# Generate unpredictable string identifiers for orders, actors and offers.
def uid():
    # Return uuid.uuid4().hex to the caller.
    return uuid.uuid4().hex


# Calculate great-circle distance in kilometres using the haversine formula.
def km(a, b, x, y):
    # Great-circle distance in kilometres.
    # Set h to math.sin(math.radians(a - x) / 2) ** 2 + math.cos(math.radians(a)) * math.cos(math.radians(x)) * math.sin(math.radians(b - y) / 2) ** 2.
    h = (
        # Supply math.sin(math.radians(a - x) / 2) ** 2 as part of the expression above.
        math.sin(math.radians(a - x) / 2) ** 2
        # Supply math.cos(math.radians(a)) as part of the expression above.
        + math.cos(math.radians(a))
        # Supply math.cos(math.radians(x)) as part of the expression above.
        * math.cos(math.radians(x))
        # Supply math.sin(math.radians(b - y) / 2) ** 2 as part of the expression above.
        * math.sin(math.radians(b - y) / 2) ** 2
    # Close the multiline expression begun above.
    )
    # Return 12742 * math.asin(math.sqrt(min(1, h))) to the caller.
    return 12742 * math.asin(math.sqrt(min(1, h)))


# Register this callable: contextmanager.
@contextmanager
# Provide a transactional SQL executor with rollback and writer serialization.
def tx(write=True):
    # Enter this branch only if pool is true.
    if pool:
        # Open pool.connection() and clean it up on exit.
        with pool.connection() as db:
            # Serialize short assignment decisions across worker processes.
            # Enter this branch only if write is true.
            if write:
                # Execute db.execute('SELECT pg_advisory_xact_lock(754221)').
                db.execute("SELECT pg_advisory_xact_lock(754221)")
            # Execute (yield (lambda sql, *args: db.execute(sql.replace('?', '%s'), args))).
            yield lambda sql, *args: db.execute(sql.replace("?", "%s"), args)
    # Handle the alternative branch when the earlier condition did not hold.
    else:
        # Set the active database connection to sqlite3.connect(os.getenv('DB_FILE', 'tomato.db'), timeout=15).
        db = sqlite3.connect(os.getenv("DB_FILE", "tomato.db"), timeout=15)
        # Set db.row_factory to lambda c, r: dict(zip((v[0] for v in c.description), r)).
        db.row_factory = lambda c, r: dict(zip((v[0] for v in c.description), r))
        # Protect the following operations so failures reach the explicit exception or cleanup branch.
        try:
            # Open db and clean it up on exit.
            with db:
                # Execute db.execute('BEGIN IMMEDIATE' if write else 'BEGIN').
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                # Execute (yield (lambda sql, *args: db.execute(sql, args))).
                yield lambda sql, *args: db.execute(sql, args)
        # Run cleanup even after a failure.
        finally:
            # Execute db.close().
            db.close()


# Initialize the connection pool and idempotent database schema.
def init():
    # Enter this branch only if pool is true.
    if pool:
        # Execute pool.open().
        pool.open()
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Iterate over open('schema.sql').read().split(';'), binding each item to sql.
        for sql in open("schema.sql").read().split(";"):
            # Enter this branch only if sql.strip() is true.
            if sql.strip():
                # Execute q(sql).
                q(sql)
