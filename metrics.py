# Document this module or function without affecting the business logic.
"""Bounded in-process HTTP observations plus live database counters."""

# Import deque from collections for use by this module.
from collections import deque
# Import Lock from threading for use by this module.
from threading import Lock
# Load time for the operations in this module.
import time

# Set the bounded candidate or latency observations to deque(maxlen=2000).
samples = deque(maxlen=2000)
# Set lock to Lock().
lock = Lock()


# Append a response duration and status to a bounded thread-safe sample.
def observe(duration, status):
    # Open lock and clean it up on exit.
    with lock:
        # Execute samples.append((duration, status)).
        samples.append((duration, status))


# Combine database counts with recent response latency and errors.
def summary(q):
    # Set the current wall-clock timestamp to time.time().
    now = time.time()
    # Open lock and clean it up on exit.
    with lock:
        # Set recent to list(samples).
        recent = list(samples)
    # Set durations to sorted((x[0] for x in recent)).
    durations = sorted(x[0] for x in recent)
    # Nearest-rank 95th percentile; null means no observations yet.
    # Set index to max(0, (95 * len(durations) + 99) // 100 - 1).
    index = max(0, (95 * len(durations) + 99) // 100 - 1)
    # Set totals to {v['status']: v['n'] for v in q('SELECT status,count(*) AS n FROM orders GROUP BY status').fetchall()}.
    totals = {v["status"]: v["n"] for v in q("SELECT status,count(*) AS n FROM orders GROUP BY status").fetchall()}
    # Set retries to q("SELECT count(*) AS n FROM offers WHERE state IN ('EXPIRED','DECLINED','RIDER_OFFLINE')").fetchone()['n'].
    retries = q("SELECT count(*) AS n FROM offers WHERE state IN ('EXPIRED','DECLINED','RIDER_OFFLINE')").fetchone()["n"]
    # Set waiting to q('SELECT count(*) AS n FROM jobs WHERE due<=?', now).fetchone()['n'].
    waiting = q("SELECT count(*) AS n FROM jobs WHERE due<=?", now).fetchone()["n"]
    # Set online to q("SELECT count(*) AS n FROM actors WHERE role='rider' AND seen>?", now - 60).fetchone()['n'].
    online = q("SELECT count(*) AS n FROM actors WHERE role='rider' AND seen>?", now - 60).fetchone()["n"]
    # Set open_offers to q("SELECT count(*) AS n FROM offers WHERE state='OPEN' AND deadline>?", now).fetchone()['n'].
    open_offers = q("SELECT count(*) AS n FROM offers WHERE state='OPEN' AND deadline>?", now).fetchone()["n"]
    # Oldest unassigned ready order is a useful indication of dispatch pressure.
    # Set oldest to q("SELECT min(updated) AS t FROM orders WHERE status='READY' AND rider IS NULL").fetchone()['t'].
    oldest = q("SELECT min(updated) AS t FROM orders WHERE status='READY' AND rider IS NULL").fetchone()["t"]
    # Return dict(orders=totals, online_riders=online, due_jobs=waiting, active_offers=open_offers, released_offers=retries, oldest_wait_seconds=… to the caller.
    return dict(orders=totals, online_riders=online, due_jobs=waiting, active_offers=open_offers,
                # Supply oldest_wait_seconds=round(max(0, now - oldest), 1) if oldest else 0 as part of the expression above.
                released_offers=retries, oldest_wait_seconds=round(max(0, now - oldest), 1) if oldest else 0,
                # Supply p95_ms=round(durations[index], 2) if durations else None as part of the expression above.
                sample_count=len(recent), p95_ms=round(durations[index], 2) if durations else None,
                # Supply server_errors=sum((s >= 500 for _, s in recent)) as part of the expression above.
                server_errors=sum(s >= 500 for _, s in recent))
