# Document this module or function without affecting the business logic.
"""Additional integration checks for dispatch, access control and bonus behavior."""

# Load simulate for the operations in this module.
import simulate as s
# Load time for the operations in this module.
import time
# Import ThreadPoolExecutor from concurrent.futures for use by this module.
from concurrent.futures import ThreadPoolExecutor
# Import TestClient from fastapi.testclient for use by this module.
from fastapi.testclient import TestClient
# Import tx from store for use by this module.
from store import tx
# Import buckets from limits for use by this module.
from limits import buckets
# Import deque from collections for use by this module.
from collections import deque

# Open TestClient(s.main.app), ThreadPoolExecutor(6) and clean it up on exit.
with TestClient(s.main.app) as c, ThreadPoolExecutor(6) as pool:
    # Set s.client to c.
    s.client = c
    # Send the API test request for 'eval/actors' and require its expected status. Store the result in seed.
    seed = s.call(
        # Supply 'eval/actors' as part of the expression above.
        "eval/actors",
        # Supply dict as part of the expression above.
        body=dict(
            # Supply riders=3 as part of the expression above.
            riders=3,
            # Supply customers=2 as part of the expression above.
            customers=2,
            # Supply restaurants=1 as part of the expression above.
            restaurants=1,
            # Supply rider_capacity=2 as part of the expression above.
            rider_capacity=2,
            # Supply near=dict(lat=17.4, lng=78.45) as part of the expression above.
            near=dict(lat=17.4, lng=78.45),
        # Close the multiline expression begun above.
        ),
    # Close the multiline expression begun above.
    )
    # Set (s.customer, other) to seed['customers'].
    s.customer, other = seed["customers"]
    # Set s.shop to seed['restaurants'][0].
    s.shop = seed["restaurants"][0]
    # Set (a, b, far) to seed['riders'].
    a, b, far = seed["riders"]
    # Send the API test request for s.route(a) + 'location' and require its expected status.
    s.call(s.route(a) + "location", b, dict(lat=17, lng=78), 403)
    # Send the API test request for s.route(a) + 'location' and require its expected status.
    s.call(s.route(a) + "location", a, dict(lat=91, lng=78), 422)
    # Send the API test request for 'orders' and require its expected status.
    s.call("orders", s.customer, dict(restaurant_id=s.shop["id"], total=1), 422)
    # Set order to s.create('same').
    order = s.create("same")
    # Send the API test request for 'orders' and require its expected status.
    s.call(
        # Supply 'orders' as part of the expression above.
        "orders",
        # Supply s.customer as part of the expression above.
        s.customer,
        # Supply dict(restaurant_id=s.shop['id'], total=1) as part of the expression above.
        dict(restaurant_id=s.shop["id"], total=1),
        # Supply 409 as part of the expression above.
        409,
        # Supply {'Idempotency-Key': 'same'} as part of the expression above.
        {"Idempotency-Key": "same"},
    # Close the multiline expression begun above.
    )
    # Send the API test request for 'support/ask' and require its expected status.
    s.call("support/ask", other, dict(order_id=order["id"], question="where?"), 403)
    # Send the API test request for 'orders/' + order['id'] + '/track' and require its expected status.
    s.call("orders/" + order["id"] + "/track", other, expected=403)
    # Send the API test request for 'admin/delays' and require its expected status.
    s.call("admin/delays", other, expected=403)
    # Set the synthetic administrator credential to dict(token=s.main.token('ops', 'admin')).
    admin = dict(token=s.main.token("ops", "admin"))
    # Test invariant: s.call('admin/delays', admin)[0]['delay_reason'] == 'PAYMENT_PENDING' must hold or this test fails.
    assert s.call("admin/delays", admin)[0]["delay_reason"] == "PAYMENT_PENDING"
    # Set buckets[other['id']] to deque([time.monotonic()] * 3000).
    buckets[other["id"]] = deque([time.monotonic()] * 3000)
    # Send the API test request for 'orders/' + order['id'] and require its expected status.
    s.call("orders/" + order["id"], other, expected=429)
    # Report 'PASS validation, ownership, admin, conflicting key, rate limit' to the console.
    print("PASS validation, ownership, admin, conflicting key, rate limit", flush=True)
    # Execute s.move(a, 0).
    s.move(a, 0)
    # Set the collected order identifiers to list(pool.map(s.prepare, range(4))).
    ids = list(pool.map(s.prepare, range(4)))
    # Pause the test/polling loop for 1 seconds.
    time.sleep(1)
    # Set offers to s.offers(a).
    offers = s.offers(a)
    # Test invariant: len(offers) == 2 must hold or this test fails.
    assert len(offers) == 2

    # Accept one reservation during a concurrent capacity test.
    def attempt(f):
        # Return s.call(s.win(a, f), a, {}) to the caller.
        return s.call(s.win(a, f), a, {})

    # Set the set of uniquely completed orders to list(pool.map(attempt, offers)).
    won = list(pool.map(attempt, offers))
    # Test invariant: len(set((o['id'] for o in won))) == 2 and (not s.offers(a)) must hold or this test fails.
    assert len(set(o["id"] for o in won)) == 2 and not s.offers(a)
    # Set the ordered pickup/drop route to s.call(s.route(a) + 'route', a)['stops'].
    stops = s.call(s.route(a) + "route", a)["stops"]
    # Test invariant: len(stops) == 3 and set(stops[0]['order_ids']) == {o['id'] for o in won} must hold or this test fails.
    assert len(stops) == 3 and set(stops[0]["order_ids"]) == {o["id"] for o in won}
    # Test invariant: {v['order_ids'][0] for v in stops[1:]} == set(stops[0]['order_ids']) must hold or this test fails.
    assert {v["order_ids"][0] for v in stops[1:]} == set(stops[0]["order_ids"])
    # Iterate over the collected order identifiers, binding each item to i.
    for i in ids:
        # Exercise the requested order lifecycle transition through the HTTP API.
        s.status(dict(id=i), "CANCELLED", s.shop)
    # Test invariant: not s.call(s.route(a) + 'route', a)['stops'] must hold or this test fails.
    assert not s.call(s.route(a) + "route", a)["stops"]
    # Report 'PASS capacity under parallel load, paired drops, cancellation release' to the console.
    print(
        # Supply 'PASS capacity under parallel load, paired drops, cancellation release' as part of the expression above.
        "PASS capacity under parallel load, paired drops, cancellation release",
        # Supply flush=True as part of the expression above.
        flush=True,
    # Close the multiline expression begun above.
    )
    # Six kilometres away. Normal search misses this rider. Three waiting orders trigger surge.
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Update actors: set seen=0 for matching rows.
        q("UPDATE actors SET seen=0")
    # Send the API test request for s.route(far) + 'location' and require its expected status.
    s.call(s.route(far) + "location", far, dict(lat=17.454, lng=78.45))
    # Set surge to [s.prepare(10)].
    surge = [s.prepare(10)]
    # Pause the test/polling loop for 0.5 seconds.
    time.sleep(0.5)
    # Test invariant: not s.offers(far) must hold or this test fails.
    assert not s.offers(far)
    # Execute surge.extend((s.prepare(i) for i in (11, 12, 13, 14))).
    surge.extend(s.prepare(i) for i in (11, 12, 13, 14))
    # Test invariant: s.wait_offer(far)['order_id'] in surge must hold or this test fails.
    assert s.wait_offer(far)["order_id"] in surge
    # Iterate over surge, binding each item to i.
    for i in surge:
        # Exercise the requested order lifecycle transition through the HTTP API.
        s.status(dict(id=i), "CANCELLED", s.shop)
    # Report 'PASS surge expansion with normal-radius control' to the console.
    print("PASS surge expansion with normal-radius control", flush=True)
    # Execute s.move(a, 0).
    s.move(a, 0)
    # Execute s.move(b, 20).
    s.move(b, 20)
    # Set the current order identifier to s.prepare(20).
    oid = s.prepare(20)
    # Set first to s.wait_offer(a).
    first = s.wait_offer(a)
    # Set start to time.monotonic().
    start = time.monotonic()
    # Test invariant: first['order_id'] == oid and (not s.offers(b)) must hold or this test fails.
    assert first["order_id"] == oid and not s.offers(b)
    # Pause the test/polling loop for 30.2 seconds.
    time.sleep(30.2)
    # Send the API test request for s.win(a, first) and require its expected status.
    s.call(s.win(a, first), a, {}, 409)
    # Test invariant: s.wait_offer(b)['order_id'] == oid must hold or this test fails.
    assert s.wait_offer(b)["order_id"] == oid
    # Report 'PASS actual 30-second expiry and nearest-to-next reassignment' to the console.
    print("PASS actual 30-second expiry and nearest-to-next reassignment", flush=True)
