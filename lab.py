# Document this module or function without affecting the business logic.
"""An isolated dispatch stress scenario using the actual queue and reservation code."""

# Import closing from contextlib for use by this module.
from contextlib import closing
# Import Path from pathlib for use by this module.
from pathlib import Path
# Load sqlite3 for the operations in this module.
import sqlite3
# Load time for the operations in this module.
import time
# Import lru_cache from functools for use by this module.
from functools import lru_cache

# Import assign, offline from dispatch for use by this module.
from dispatch import assign, offline
# Import read_history from history for use by this module.
from history import read_history


# Register this callable: lru_cache(maxsize=1).
@lru_cache(maxsize=1)
# Run the dispatcher against a disposable database and inspect invariants after failure.
def scenario():
    # Set start to time.perf_counter().
    start = time.perf_counter()
    # A separate disposable in-memory database cannot touch active deliveries.
    # Open closing(sqlite3.connect(':memory:')) and clean it up on exit.
    with closing(sqlite3.connect(":memory:")) as db:
        # Set db.row_factory to lambda c, r: dict(zip((v[0] for v in c.description), r)).
        db.row_factory = lambda c, r: dict(zip((v[0] for v in c.description), r))
        # Execute db.executescript(Path(__file__).with_name('schema.sql').read_text()).
        db.executescript(Path(__file__).with_name("schema.sql").read_text())

        # Execute parameterized SQL against the isolated scenario database.
        def q(sql, *args):
            # Return db.execute(sql, args) to the caller.
            return db.execute(sql, args)

        # Set the current wall-clock timestamp to time.time().
        now = time.time()
        # Insert one parameterized row into actors within this transaction.
        q("INSERT INTO actors VALUES('shop','restaurant',17.4,78.45,?,0)", now)
        # Iterate over range(60), binding each item to i.
        for i in range(60):
            # Insert one parameterized row into actors within this transaction.
            q("INSERT INTO actors VALUES(?,'rider',?,78.45,?,2)", f"R{i+1:02}", 17.4 + i * 0.0003, now)
        # Iterate over range(100), binding each item to i.
        for i in range(100):
            # Insert one parameterized row into orders within this transaction.
            q("INSERT INTO orders(id,restaurant,status,paid,updated) VALUES(?,'shop','READY',1,?)", str(i+1), now)
            # Insert one parameterized row into jobs within this transaction.
            q("INSERT INTO jobs VALUES(?,?)", str(i+1), now)
        # Process the same assign function invoked by the live queue worker.
        # Iterate over range(100), binding each item to i.
        for i in range(100):
            # Run the actual dispatch selection for this queued order.
            assign(q, str(i+1), now)
        # Set before to q("SELECT count(*) AS n FROM offers WHERE state='OPEN'").fetchone()['n'].
        before = q("SELECT count(*) AS n FROM offers WHERE state='OPEN'").fetchone()["n"]
        # Read order_id from offers with the supplied filters, without changing data. Consume all result rows. Store the result in affected.
        affected = q("SELECT order_id FROM offers WHERE rider<='R10' AND state='OPEN' ORDER BY order_id").fetchall()
        # Sign off ten nearest riders before they accept. Other reservations stay intact.
        # Iterate over range(10), binding each item to i.
        for i in range(10):
            # Execute offline(q, f'R{i + 1:02}', now + 1).
            offline(q, f"R{i+1:02}", now + 1)
        # Iterate over affected, binding each item to row.
        for row in affected:
            # Run the actual dispatch selection for this queued order.
            assign(q, row["order_id"], now + 1)
        # Set active to q("SELECT count(*) AS n FROM offers WHERE state='OPEN'").fetchone()['n'].
        active = q("SELECT count(*) AS n FROM offers WHERE state='OPEN'").fetchone()["n"]
        # Set unique_orders to q("SELECT count(DISTINCT order_id) AS n FROM offers WHERE state='OPEN'").fetchone()['n'].
        unique_orders = q("SELECT count(DISTINCT order_id) AS n FROM offers WHERE state='OPEN'").fetchone()["n"]
        # Set peak to q("SELECT max(n) AS n FROM (SELECT count(*) AS n FROM offers WHERE state='OPEN' GROUP BY rider)").fetchone()['n'].
        peak = q("SELECT max(n) AS n FROM (SELECT count(*) AS n FROM offers WHERE state='OPEN' GROUP BY rider)").fetchone()["n"]
        # Set recovered to q("SELECT count(*) AS n FROM offers WHERE state='OPEN' AND rider>'R50'").fetchone()['n'].
        recovered = q("SELECT count(*) AS n FROM offers WHERE state='OPEN' AND rider>'R50'").fetchone()["n"]
        # Set examples to [dict(order_id=row['order_id'], **read_history(q, row['order_id'])) for row in affected].
        examples = [dict(order_id=row["order_id"], **read_history(q, row["order_id"])) for row in affected]
        # Return dict(orders=100, riders=60, offline_riders=10, before=before, after=active, affected=len(affected), recovered=recovered, duplicate_o… to the caller.
        return dict(orders=100, riders=60, offline_riders=10, before=before, after=active,
                    # Supply duplicate_offers=active - unique_orders as part of the expression above.
                    affected=len(affected), recovered=recovered, duplicate_offers=active-unique_orders,
                    # Supply runtime_ms=round((time.perf_counter() - start) * 1000, 2) as part of the expression above.
                    peak_reservations=peak, capacity=2, runtime_ms=round((time.perf_counter()-start)*1000, 2),
                    # Supply examples=examples as part of the expression above.
                    examples=examples)
