# Document this module or function without affecting the business logic.
"""Persistent delayed queue. Every offer reserves capacity until accepted or released."""

# Load logging for the operations in this module.
import logging
# Load os for the operations in this module.
import os
# Load time for the operations in this module.
import time
# Import Counter from collections for use by this module.
from collections import Counter

# Import log_event, record_route from history for use by this module.
from history import log_event, record_route
# Import surge from routing for use by this module.
from routing import surge
# Import tx, uid, km from store for use by this module.
from store import tx, uid, km

# Set the configured search radius to float(os.getenv('RADIUS_KM', '5')).
radius = float(os.getenv("RADIUS_KM", "5"))


# Count accepted orders plus unexpired open offers against rider capacity.
def load(q, r, now):
    # Count accepted work and unexpired reservations together.
    # Return q("SELECT count(*) AS n FROM orders WHERE rider=? AND status IN ('READY','PICKED_UP')", r).fetchone()['n'] + q("SELECT count(*) AS n… to the caller.
    return (
        # Supply q("SELECT count(*) AS n FROM orders WHERE rider=? AND status IN ('READY','PICKED_UP')", r).fetchone()['n'] as part of the expression above.
        q("SELECT count(*) AS n FROM orders WHERE rider=? AND status IN ('READY','PICKED_UP')", r).fetchone()["n"]
        # Supply q("SELECT count(*) AS n FROM offers WHERE rider=? AND state='OPEN' AND deadline>?", r, now).fetchone()['n'] as part of the expression above.
        + q("SELECT count(*) AS n FROM offers WHERE rider=? AND state='OPEN' AND deadline>?", r, now).fetchone()["n"]
    # Close the multiline expression begun above.
    )


# Close one offer, release its reservation, record why, and make its job due.
def release(q, offer, state, now):
    # Only callers holding the write transaction may release an open reservation.
    # Update offers: set state=?,deadline=? for matching rows.
    q("UPDATE offers SET state=?,deadline=? WHERE offer_id=?", state, now, offer["offer_id"])
    # Update jobs: set due=? for matching rows.
    q("UPDATE jobs SET due=? WHERE order_id=?", now, offer["order_id"])
    # Persist state in the order’s audit trail before committing.
    log_event(q, offer["order_id"], state, rider=offer["rider"][:8], offer=offer["offer_id"][:8])


# Set the last-seen timestamp to zero and release all open reservations.
def offline(q, rider, now):
    # Explicit sign-off removes the rider from future searches immediately.
    # Update actors: set seen=0 for matching rows.
    q("UPDATE actors SET seen=0 WHERE id=? AND role='rider'", rider)
    # Read * from offers with the supplied filters, without changing data. Consume all result rows. Store the result in offers.
    offers = q("SELECT * FROM offers WHERE rider=? AND state='OPEN'", rider).fetchall()
    # Iterate over offers, binding each item to offer.
    for offer in offers:
        # Atomically free this reservation and schedule the order for a new dispatch attempt.
        release(q, offer, "RIDER_OFFLINE", now)
    # Accepted orders remain assigned: automatic reassignment could double-dispatch food.
    # Recompute and record route ETAs affected by this rider.
    record_route(q, rider)
    # Return len(offers) to the caller.
    return len(offers)


# Search for the nearest eligible rider and offer atomically, or schedule a retry.
def assign(q, oid, now):
    # Expire only the active order's reservation before choosing its next rider.
    # Read * from offers with the supplied filters, without changing data. Consume all result rows. Store the result in expired.
    expired = q("SELECT * FROM offers WHERE order_id=? AND state='OPEN' AND deadline<=?", oid, now).fetchall()
    # Iterate over expired, binding each item to offer.
    for offer in expired:
        # Atomically free this reservation and schedule the order for a new dispatch attempt.
        release(q, offer, "EXPIRED", now)
    # Read a.* from actors with the supplied filters, without changing data. Consume the first result. Store the result in shop.
    shop = q(
        # Supply "SELECT a.* FROM actors a JOIN orders o ON a.id=o.restaurant WHERE o.id=? AND o.status='READY' AND o.rider IS NULL" as part of the expression above.
        "SELECT a.* FROM actors a JOIN orders o ON a.id=o.restaurant WHERE o.id=? AND o.status='READY' AND o.rider IS NULL",
        # Supply oid as part of the expression above.
        oid,
    # Continue: Read a.* from actors with the supplied filters, without changing data. Consume the first result. Store the result in shop.
    ).fetchone()
    # Enter this branch only if not shop is true.
    if not shop:
        # Remove matching jobs rows; the WHERE clause limits the change.
        q("DELETE FROM jobs WHERE order_id=?", oid)
        # Return without a result to the caller.
        return
    # A stale or duplicate queue entry must never create a second open offer.
    # Read deadline from offers with the supplied filters, without changing data. Consume the first result. Store the result in existing.
    existing = q("SELECT deadline FROM offers WHERE order_id=? AND state='OPEN'", oid).fetchone()
    # Enter this branch only if existing is true.
    if existing:
        # Update jobs: set due=? for matching rows.
        q("UPDATE jobs SET due=? WHERE order_id=?", existing["deadline"], oid)
        # Return without a result to the caller.
        return
    # Set (x, y) to (shop['lat'], shop['lng']).
    x, y = shop["lat"], shop["lng"]
    # Set the kitchen surge indicator to surge(q, shop['id'], now).
    busy = surge(q, shop["id"], now)
    # Set the actual dispatch radius for this attempt to radius * 1.5 if busy else radius.
    search_radius = radius * 1.5 if busy else radius
    # Set span to search_radius / 110.
    span = search_radius / 110
    # Read * from actors with the supplied filters, without changing data. Consume all result rows. Store the result in candidates.
    candidates = q(
        # Supply "SELECT * FROM actors WHERE role='rider' AND lat BETWEEN ? AND ? AND seen>?" as part of the expression above.
        "SELECT * FROM actors WHERE role='rider' AND lat BETWEEN ? AND ? AND seen>?",
        # Supply x - span as part of the expression above.
        x - span, x + span, now - 60,
    # Continue: Read * from actors with the supplied filters, without changing data. Consume all result rows. Store the result in candidates.
    ).fetchall()
    # Set riders in recent-offer cooldown to {v['rider'] for v in q('SELECT rider FROM offers WHERE order_id=? AND deadline>?', oid, now - 60)}.
    skipped = {
        # Supply v['rider'] as part of the expression above.
        v["rider"]
        # Read rider from offers with the supplied filters, without changing data.
        for v in q("SELECT rider FROM offers WHERE order_id=? AND deadline>?", oid, now - 60)
    # Close the multiline expression begun above.
    }
    # Set the next scheduled dispatch time to now + (0.4 if busy else 1).
    due = now + (0.4 if busy else 1)
    # Aggregate active work once instead of issuing a query for every candidate.
    # Set active and reserved workload by rider to {v['rider']: v['n'] for v in q("SELECT rider,count(*) AS n FROM (\n    SELECT rider FROM orders WHERE rider IS NOT NULL AND status I….
    loads = {
        # Supply v['rider'] as part of the expression above.
        v["rider"]: v["n"]
        # Supply v as part of the expression above.
        for v in q(
            # Continue: Set active and reserved workload by rider to {v['rider']: v['n'] for v in q("SELECT rider,count(*) AS n FROM (\n    SELECT rider FROM orders WHERE rider IS NOT NULL AND status I….
            """SELECT rider,count(*) AS n FROM (
    SELECT rider FROM orders WHERE rider IS NOT NULL AND status IN ('READY','PICKED_UP')
    UNION ALL SELECT rider FROM offers WHERE state='OPEN' AND deadline>?) AS reserved
    GROUP BY rider""", now,
        # Close the multiline expression begun above.
        )
    # Close the multiline expression begun above.
    }

    # Sort by exact distance, workload tie-breaker, then stable rider ID.
    def rank(a):
        # Set n to loads.get(a['id'], 0).
        n = loads.get(a["id"], 0)
        # Distance comes first; workload only breaks exact ties.
        # Return (km(x, y, a['lat'], a['lng']), n if busy else -n, a['id']) to the caller.
        return (km(x, y, a["lat"], a["lng"]), n if busy else -n, a["id"])

    # Set the selected rider to None.
    chosen = None
    # Set the bounded candidate or latency observations to [].
    samples = []
    # Set the grouped outcome counts to Counter().
    counts = Counter()
    # Iterate over sorted(candidates, key=rank), binding each item to a.
    for a in sorted(candidates, key=rank):
        # Set (distance, _, r) to rank(a).
        distance, _, r = rank(a)
        # Enter this branch only if distance > search_radius is true.
        if distance > search_radius:
            # Update 'OUTSIDE_RADIUS' from the grouped outcome counts using 1.
            counts["OUTSIDE_RADIUS"] += 1
            # Skip the remaining loop body and inspect the next item.
            continue
        # Set already occupied or reserved rider capacity to loads.get(r, 0).
        used = loads.get(r, 0)
        # Enter this branch only if r in skipped is true.
        if r in skipped:
            # Set the current decision reason to 'RECENT_OFFER'.
            reason = "RECENT_OFFER"
        # Handle the alternative branch when the earlier condition did not hold.
        elif used >= a["capacity"]:
            # Set the current decision reason to 'FULL'.
            reason = "FULL"
        # Handle the alternative branch when the earlier condition did not hold.
        elif chosen is None:
            # Set the selected rider to r.
            chosen = r
            # Set the current decision reason to 'SELECTED'.
            reason = "SELECTED"
            # Set the next scheduled dispatch time to now + 30.
            due = now + 30
            # Insert one parameterized row into offers within this transaction.
            q("INSERT INTO offers VALUES(?,?,?,?,'OPEN')", uid(), oid, r, due)
        # Handle the alternative branch when the earlier condition did not hold.
        else:
            # Set the current decision reason to 'LOWER_RANK'.
            reason = "LOWER_RANK"
        # Update reason from the grouped outcome counts using 1.
        counts[reason] += 1
        # Keep a bounded sample of actual evaluated candidates, always including the winner.
        # Enter this branch only if len(samples) < 8 or reason == 'SELECTED' is true.
        if len(samples) < 8 or reason == "SELECTED":
            # Execute samples.append(dict(rider=r[:8], meters=round(distance * 1000), used=used, capacity=a['capacity'], reason=reason)).
            samples.append(dict(rider=r[:8], meters=round(distance * 1000), used=used, capacity=a["capacity"], reason=reason))
    # Store the evidence in the same transaction that created the offer.
    # Persist 'OFFERED' if chosen else 'WAITING' in the order’s audit trail before committing.
    log_event(q, oid, "OFFERED" if chosen else "WAITING",
              # Supply radius_km=search_radius as part of the expression above.
              radius_km=search_radius, surge=busy, counts=dict(counts), candidates=samples,
              # Supply selected=chosen[:8] if chosen else None as part of the expression above.
              eligible_scanned=len(candidates), selected=chosen[:8] if chosen else None)
    # Update jobs: set due=? for matching rows.
    q("UPDATE jobs SET due=? WHERE order_id=?", due, oid)


# Poll durable due jobs asynchronously and roll back failed batches.
def worker(stop):
    # Repeat while not stop.wait(0.12) remains true.
    while not stop.wait(0.12):
        # Protect the following operations so failures reach the explicit exception or cleanup branch.
        try:
            # Open tx(False) and clean it up on exit.
            with tx(False) as q:
                # Enter this branch only if not q('SELECT 1 FROM jobs WHERE due<=? LIMIT 1', time.time()).fetchone() is true.
                if not q("SELECT 1 FROM jobs WHERE due<=? LIMIT 1", time.time()).fetchone():
                    # Skip the remaining loop body and inspect the next item.
                    continue
            # Open tx() and clean it up on exit.
            with tx() as q:
                # One bounded batch limits how long other writers wait.
                # Iterate over q('SELECT * FROM jobs WHERE due<=? ORDER BY due LIMIT 20', time.time()).fetchall(), binding each item to job.
                for job in q("SELECT * FROM jobs WHERE due<=? ORDER BY due LIMIT 20", time.time()).fetchall():
                    # Run the actual dispatch selection for this queued order.
                    assign(q, job["order_id"], time.time())
        # Handle Exception errors without proceeding as if the operation succeeded.
        except Exception:
            # Report 'Queue transaction rolled back' to the console.
            logging.exception("Queue transaction rolled back")
