# Document this module or function without affecting the business logic.
"""A transactional, per-order audit trail with bounded read pages."""

# Load json for the operations in this module.
import json
# Load math for the operations in this module.
import math
# Load time for the operations in this module.
import time

# Import trip from routing for use by this module.
from routing import trip
# Import km from store for use by this module.
from store import km


# Append one event inside the same transaction as its underlying business operation.
def log_event(q, oid, kind, **detail):
    # The caller holds the same write transaction as the business operation.
    # Read seq,kind,detail from replay with the supplied filters, without changing data. Consume the first result. Store the result in prev.
    prev = q(
        # Supply 'SELECT seq,kind,detail FROM replay WHERE order_id=? ORDER BY seq DESC LIMIT 1' as part of the expression above.
        "SELECT seq,kind,detail FROM replay WHERE order_id=? ORDER BY seq DESC LIMIT 1",
        # Supply oid as part of the expression above.
        oid,
    # Continue: Read seq,kind,detail from replay with the supplied filters, without changing data. Consume the first result. Store the result in prev.
    ).fetchone()
    # Set the validated request body to json.dumps(detail, separators=(',', ':'), sort_keys=True).
    body = json.dumps(detail, separators=(",", ":"), sort_keys=True)
    # Suppress identical waiting and ETA samples to avoid repetitive audit writes.
    # Enter this branch only if prev and kind in ('WAITING', 'ETA') and (prev['kind'] == kind) and (prev['detail'] == body) is true.
    if prev and kind in ("WAITING", "ETA") and prev["kind"] == kind and prev["detail"] == body:
        # Return without a result to the caller.
        return
    # Set the increasing audit sequence number to prev['seq'] + 1 if prev else 1.
    seq = prev["seq"] + 1 if prev else 1
    # Insert one parameterized row into replay within this transaction.
    q("INSERT INTO replay VALUES(?,?,?,?,?)", oid, seq, time.time(), kind, body)


# Read at most one bounded page of per-order events in sequence order.
def read_history(q, oid, after=0, limit=200):
    # Sequence numbers, not wall-clock time, define a stable order across clock jumps.
    # Read * from replay with the supplied filters, without changing data. Consume all result rows. Store the result in rows.
    rows = q(
        # Supply 'SELECT * FROM replay WHERE order_id=? AND seq>? ORDER BY seq LIMIT ?' as part of the expression above.
        "SELECT * FROM replay WHERE order_id=? AND seq>? ORDER BY seq LIMIT ?",
        # Supply limit + 1 as part of the expression above.
        oid, after, limit + 1,
    # Continue: Read * from replay with the supplied filters, without changing data. Consume all result rows. Store the result in rows.
    ).fetchall()
    # Set more to len(rows) > limit.
    more = len(rows) > limit
    # Set rows to rows[:limit].
    rows = rows[:limit]
    # Set events to [dict(seq=r['seq'], at=r['at_time'], kind=r['kind'], detail=json.loads(r['detail'])) for r in rows].
    events = [
        # Supply dict(seq=r['seq'], at=r['at_time'], kind=r['kind'], detail=json.loads(r['detail'])) as part of the expression above.
        dict(seq=r["seq"], at=r["at_time"], kind=r["kind"], detail=json.loads(r["detail"]))
        # Supply rows as part of the expression above.
        for r in rows
    # Close the multiline expression begun above.
    ]
    # Return dict(events=events, next_after=events[-1]['seq'] if events else after, has_more=more) to the caller.
    return dict(events=events, next_after=events[-1]["seq"] if events else after, has_more=more)


# Estimate travel time with a 20 km/h heuristic and stop delays.
def estimate(stops, x, y, oid):
    # Reuse one formula for live tracking and the recorded estimate.
    # Set the accumulated travel estimate in minutes to 0.
    minutes = 0
    # Iterate over the ordered pickup/drop route, binding each item to stop.
    for stop in stops:
        # Update the accumulated travel estimate in minutes using 3 * km(x, y, stop['lat'], stop['lng']).
        minutes += 3 * km(x, y, stop["lat"], stop["lng"])
        # Set (x, y) to (stop['lat'], stop['lng']).
        x, y = stop["lat"], stop["lng"]
        # Enter this branch only if stop['kind'] == 'pickup' is true.
        if stop["kind"] == "pickup":
            # Update the accumulated travel estimate in minutes using 2.
            minutes += 2
        # Handle the alternative branch when the earlier condition did not hold.
        elif oid in stop["order_ids"]:
            # Stop the nearest loop once the current outcome is known.
            break
        # Handle the alternative branch when the earlier condition did not hold.
        else:
            # Update the accumulated travel estimate in minutes using 1.
            minutes += 1
    # Return max(1, math.ceil(minutes)) to the caller.
    return max(1, math.ceil(minutes))


# Record ETA changes for orders affected by the rider’s current route.
def record_route(q, rider):
    # No route remains after the last delivery; the terminal event records ETA 0.
    # Set the ordered pickup/drop route to trip(q, rider).
    stops = trip(q, rider)
    # Enter this branch only if not stops is true.
    if not stops:
        # Return without a result to the caller.
        return
    # Read * from actors with the supplied filters, without changing data. Consume the first result. Store the result in a.
    a = q("SELECT * FROM actors WHERE id=?", rider).fetchone()
    # Iterate over the ordered pickup/drop route, binding each item to stop.
    for stop in stops:
        # Enter this branch only if stop['kind'] == 'drop' is true.
        if stop["kind"] == "drop":
            # Set the current order identifier to stop['order_ids'][0].
            oid = stop["order_ids"][0]
            # Set value to estimate(stops, a['lat'], a['lng'], oid) if a['seen'] > time.time() - 60 else None.
            value = estimate(stops, a["lat"], a["lng"], oid) if a["seen"] > time.time() - 60 else None
            # Persist 'ETA' in the order’s audit trail before committing.
            log_event(q, oid, "ETA", minutes=value)
