# Document this module or function without affecting the business logic.
"""In-process integration suite. Always starts with its own disposable database."""

# Load os, tempfile, sys, time, json, hmac, threading, uuid, asyncio for the operations in this module.
import os, tempfile, sys, time, json, hmac, threading, uuid, asyncio
# Import ThreadPoolExecutor from concurrent.futures for use by this module.
from concurrent.futures import ThreadPoolExecutor
# Import Counter from collections for use by this module.
from collections import Counter
# Import TestClient from fastapi.testclient for use by this module.
from fastapi.testclient import TestClient

# Set the disposable test directory to tempfile.TemporaryDirectory().
tmp = tempfile.TemporaryDirectory()
# Execute os.environ.update(DB_FILE=tmp.name + '/test.db', ENABLE_EVAL='true', DATABASE_URL=os.getenv('TEST_DATABASE_URL', ''), WEBHOOK_SECRET….
os.environ.update(
    # Supply DB_FILE=tmp.name + '/test.db' as part of the expression above.
    DB_FILE=tmp.name + "/test.db",
    # Supply ENABLE_EVAL='true' as part of the expression above.
    ENABLE_EVAL="true",
    # Supply DATABASE_URL=os.getenv('TEST_DATABASE_URL', '') as part of the expression above.
    DATABASE_URL=os.getenv("TEST_DATABASE_URL", ""),
    # Supply WEBHOOK_SECRET='test-only-local' as part of the expression above.
    WEBHOOK_SECRET="test-only-local",
# Close the multiline expression begun above.
)
# Enter this branch only if os.environ['DATABASE_URL'] is true.
if os.environ["DATABASE_URL"]:
    # Load psycopg for the operations in this module.
    import psycopg

    # Only run against an empty test database, never the deployed database.
    # Open psycopg.connect(os.environ['DATABASE_URL']) and clean it up on exit.
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        # Enter this branch only if db.execute('SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() LIMIT 1').fetchone() is true.
        if db.execute(
            # Supply 'SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() LIMIT 1' as part of the expression above.
            "SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() LIMIT 1"
        # Continue: Enter this branch only if db.execute('SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() LIMIT 1').fetchone() is true.
        ).fetchone():
            # Stop this path by raising SystemExit('Use an empty dedicated test database.').
            raise SystemExit("Use an empty dedicated test database.")
# Load main for the operations in this module.
import main
# Import tx from store for use by this module.
from store import tx


# Send a test request and assert its expected HTTP status.
def call(path, user=None, body=None, expected=200, headers=None, raw=None):
    # Set h to headers or {}.
    h = headers or {}
    # Enter this branch only if user is true.
    if user:
        # Set h['Authorization'] to 'Bearer ' + user['token'].
        h["Authorization"] = "Bearer " + user["token"]
    # Set the current rider or row to client.request('POST' if body is not None or raw else 'GET', '/api/' + path, json=body, headers=h, content=raw).
    r = client.request(
        # Supply 'POST' if body is not None or raw else 'GET' as part of the expression above.
        "POST" if body is not None or raw else "GET",
        # Supply '/api/' + path as part of the expression above.
        "/api/" + path,
        # Supply json=body as part of the expression above.
        json=body,
        # Supply headers=h as part of the expression above.
        headers=h,
        # Supply content=raw as part of the expression above.
        content=raw,
    # Close the multiline expression begun above.
    )
    # Test invariant: r.status_code == expected must hold or this test fails.
    assert r.status_code == expected, (path, r.status_code, r.text)
    # Return r.json() to the caller.
    return r.json()


# Create a signed synthetic webhook and optionally exercise invalid signatures and replay.
def pay(o, negative=False):
    # Set the exact webhook request bytes to json.dumps(dict(id=uuid.uuid4().hex, type='payment.succeeded', data=dict(order_id=o['id'], amount=o['total']))).encode().
    raw = json.dumps(
        # Supply dict as part of the expression above.
        dict(
            # Supply id=uuid.uuid4().hex as part of the expression above.
            id=uuid.uuid4().hex,
            # Supply type='payment.succeeded' as part of the expression above.
            type="payment.succeeded",
            # Supply data=dict(order_id=o['id'], amount=o['total']) as part of the expression above.
            data=dict(order_id=o["id"], amount=o["total"]),
        # Close the multiline expression begun above.
        )
    # Continue: Set the exact webhook request bytes to json.dumps(dict(id=uuid.uuid4().hex, type='payment.succeeded', data=dict(order_id=o['id'], amount=o['total']))).encode().
    ).encode()

    # Send one payment webhook test using supplied timestamp and signature.
    def send(t, signature, status):
        # Send the API test request for 'payments/webhook' and require its expected status.
        call(
            # Supply 'payments/webhook' as part of the expression above.
            "payments/webhook",
            # Continue: Send the API test request for 'payments/webhook' and require its expected status.
            headers={
                # Supply 'application/json' as part of the expression above.
                "Content-Type": "application/json",
                # Supply f't={t},v1={signature}' as part of the expression above.
                "X-Signature": f"t={t},v1={signature}",
            # Close the multiline expression begun above.
            },
            # Supply raw=raw as part of the expression above.
            raw=raw,
            # Supply expected=status as part of the expression above.
            expected=status,
        # Close the multiline expression begun above.
        )

    # Set t to int(time.time()).
    t = int(time.time())

    # Independently calculate the expected test webhook HMAC.
    def signed(n):
        # Return hmac.digest(b'test-only-local', str(n).encode() + b'.' + raw, 'sha256').hex() to the caller.
        return hmac.digest(
            # Supply str(n).encode() + b'.' + raw as part of the expression above.
            b"test-only-local", str(n).encode() + b"." + raw, "sha256"
        # Continue: Return hmac.digest(b'test-only-local', str(n).encode() + b'.' + raw, 'sha256').hex() to the caller.
        ).hex()

    # Enter this branch only if negative is true.
    if negative:
        # Execute send(t, 'bad', 401).
        send(t, "bad", 401)
        # Execute send(t - 500, signed(t - 500), 401).
        send(t - 500, signed(t - 500), 401)
    # Execute send(t, signed(t), 200).
    send(t, signed(t), 200)
    # Enter this branch only if negative is true.
    if negative:
        # Execute send(t, signed(t), 409).
        send(t, signed(t), 409)


# Insert a new order once per customer idempotency key and identical request body.
def create(i):
    # Return call('orders', customer, {'restaurant_id': shop['id'], 'total': 299, 'delivery': {'lat': 17.421, 'lng': 78.48}}, 201, {'Idempotency-… to the caller.
    return call(
        # Supply 'orders' as part of the expression above.
        "orders",
        # Supply customer as part of the expression above.
        customer,
        # Continue: Return call('orders', customer, {'restaurant_id': shop['id'], 'total': 299, 'delivery': {'lat': 17.421, 'lng': 78.48}}, 201, {'Idempotency-… to the caller.
        {
            # Supply 'restaurant_id' as part of the expression above.
            "restaurant_id": shop["id"],
            # Supply 'total' as part of the expression above.
            "total": 299,
            # Supply {'lat': 17.421, 'lng': 78.48} as part of the expression above.
            "delivery": {"lat": 17.421, "lng": 78.48},
        # Close the multiline expression begun above.
        },
        # Supply 201 as part of the expression above.
        201,
        # Supply {'Idempotency-Key': str(i)} as part of the expression above.
        {"Idempotency-Key": str(i)},
    # Close the multiline expression begun above.
    )


# Call the order status endpoint with a chosen actor and expected status.
def status(o, s, user, code=200):
    # Return call('orders/' + o['id'] + '/status', user, dict(status=s), code) to the caller.
    return call("orders/" + o["id"] + "/status", user, dict(status=s), code)


# Create, pay, accept and mark one order ready for automated dispatch.
def prepare(i):
    # Set the order row or order response to create(i).
    o = create(i)
    # Execute pay(o).
    pay(o)
    # Exercise the requested order lifecycle transition through the HTTP API.
    status(o, "ACCEPTED", shop)
    # Exercise the requested order lifecycle transition through the HTTP API.
    status(o, "READY", shop)
    # Return 'id' from the order row or order response to the caller.
    return o["id"]


# Construct the API path prefix for a particular synthetic rider.
def route(r):
    # Return 'riders/' + r['id'] + '/' to the caller.
    return "riders/" + r["id"] + "/"


# Send a synthetic location ping near the restaurant.
def move(r, i):
    # Return call(route(r) + 'location', r, dict(lat=17.4 + i * 5e-05, lng=78.45 + time.time() % 30 * 1e-05)) to the caller.
    return call(
        # Supply route(r) + 'location' as part of the expression above.
        route(r) + "location",
        # Supply r as part of the expression above.
        r,
        # Supply dict(lat=17.4 + i * 5e-05, lng=78.45 + time.time() % 30 * 1e-05) as part of the expression above.
        dict(lat=17.4 + i * 0.00005, lng=78.45 + (time.time() % 30) * 0.00001),
    # Close the multiline expression begun above.
    )


# Read the rider inbox using its own bearer token.
def offers(r):
    # Return 'offers' from call(route(r) + 'offers', r) to the caller.
    return call(route(r) + "offers", r)["offers"]


# Poll until a reservation is available; fail if dispatch is too slow.
def wait_offer(r):
    # Iterate over range(100), binding each item to _.
    for _ in range(100):
        # Enter this branch only if (found := offers(r)) is true.
        if found := offers(r):
            # Return 0 from found to the caller.
            return found[0]
        # Pause the test/polling loop for 0.05 seconds.
        time.sleep(0.05)
    # Stop this path by raising AssertionError('Missing offer').
    raise AssertionError("Missing offer")


# Construct the accept URL for one particular rider and offer.
def win(r, f):
    # Return route(r) + 'offers/' + f['offer_id'] + '/accept' to the caller.
    return route(r) + "offers/" + f["offer_id"] + "/accept"


# Exercise the mandatory contract and concurrency edge cases.
def checks():
    # Set (a, b) to riders[:2].
    a, b = riders[:2]
    # Execute move(a, 0).
    move(a, 0)
    # Execute move(b, 10).
    move(b, 10)
    # Test invariant: len({o['id'] for o in threads.map(create, ['repeat'] * 10)}) == 1 must hold or this test fails.
    assert len({o["id"] for o in threads.map(create, ["repeat"] * 10)}) == 1
    # Set the order row or order response to create('repeat').
    o = create("repeat")
    # Set p to 'orders/' + o['id'].
    p = "orders/" + o["id"]
    # Send the API test request for p and require its expected status.
    call(p, other, expected=403)
    # Send the API test request for p and require its expected status.
    call(p, expected=401)
    # Exercise the requested order lifecycle transition through the HTTP API.
    status(o, "ACCEPTED", shop, 409)
    # Execute pay(o, True).
    pay(o, True)
    # Exercise the requested order lifecycle transition through the HTTP API.
    status(o, "READY", shop, 409)
    # Exercise the requested order lifecycle transition through the HTTP API.
    status(o, "ACCEPTED", shop)
    # Exercise the requested order lifecycle transition through the HTTP API.
    status(o, "READY", shop)
    # Set the request fingerprint or current offer to wait_offer(a).
    f = wait_offer(a)
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Update offers: set deadline=? for matching rows.
        q(
            # Supply 'UPDATE offers SET deadline=? WHERE offer_id=?' as part of the expression above.
            "UPDATE offers SET deadline=? WHERE offer_id=?",
            # Supply time.time() - 1 as part of the expression above.
            time.time() - 1,
            # Supply f['offer_id'] as part of the expression above.
            f["offer_id"],
        # Close the multiline expression begun above.
        )
        # Update jobs: set due=0 for matching rows.
        q("UPDATE jobs SET due=0")
    # Send the API test request for win(a, f) and require its expected status.
    call(win(a, f), a, {}, 409)
    # Set the request fingerprint or current offer to wait_offer(b).
    f = wait_offer(b)

    # Compete to accept the same offer; only one request may win.
    def race(_):
        # Return client.post('/api/' + win(b, f), headers={'Authorization': 'Bearer ' + b['token']}).status_code to the caller.
        return client.post(
            # Supply headers={'Authorization': 'Bearer ' + b['token']} as part of the expression above.
            "/api/" + win(b, f), headers={"Authorization": "Bearer " + b["token"]}
        # Continue: Return client.post('/api/' + win(b, f), headers={'Authorization': 'Bearer ' + b['token']}).status_code to the caller.
        ).status_code

    # Test invariant: Counter(threads.map(race, range(20))) == {200: 1, 409: 19} must hold or this test fails.
    assert Counter(threads.map(race, range(20))) == {200: 1, 409: 19}
    # Test invariant: call(p, customer)['rider_id'] == b['id'] must hold or this test fails.
    assert call(p, customer)["rider_id"] == b["id"]
    # Iterate over [('why is it late?', 'delay'), ('where is my order?', 'track')], binding each item to (text, intent).
    for text, intent in [("why is it late?", "delay"), ("where is my order?", "track")]:
        # Send the API test request for 'support/ask' and require its expected status. Store the result in ans.
        ans = call("support/ask", customer, dict(question=text, order_id=o["id"]))
        # Test invariant: ans['intent'] == intent and ans['status'] == 'READY' must hold or this test fails.
        assert ans["intent"] == intent and ans["status"] == "READY", ans
    # Exercise the requested order lifecycle transition through the HTTP API.
    status(o, "PICKED_UP", b)
    # Set eta to call(p, customer)['eta_minutes'].
    eta = call(p, customer)["eta_minutes"]
    # Send the API test request for route(b) + 'location' and require its expected status.
    call(route(b) + "location", b, dict(lat=17.421, lng=78.48))
    # Test invariant: call(p, customer)['eta_minutes'] < eta must hold or this test fails.
    assert call(p, customer)["eta_minutes"] < eta
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Update actors: set seen=0 for matching rows.
        q("UPDATE actors SET seen=0 WHERE role='rider'")
    # Test invariant: call(p, customer)['location'] is None must hold or this test fails.
    assert call(p, customer)["location"] is None
    # Exercise the requested order lifecycle transition through the HTTP API.
    status(o, "DELIVERED", b)
    # Test invariant: '"DELIVERED"' in client.get('/api/' + p + '/track', headers={'Authorization': 'Bearer ' + customer['token']}).text must hold or this test fails.
    assert (
        # Supply '"DELIVERED"' as part of the expression above.
        '"DELIVERED"'
        # Supply client.get as part of the expression above.
        in client.get(
            # Supply '/api/' + p + '/track' as part of the expression above.
            "/api/" + p + "/track",
            # Supply headers={'Authorization': 'Bearer ' + customer['token']} as part of the expression above.
            headers={"Authorization": "Bearer " + customer["token"]},
        # Continue: Test invariant: '"DELIVERED"' in client.get('/api/' + p + '/track', headers={'Authorization': 'Bearer ' + customer['token']}).text must hold or this test fails.
        ).text
    # Close the multiline expression begun above.
    )
    # Exercise the requested order lifecycle transition through the HTTP API.
    status(create("cancel"), "CANCELLED", customer)
    # Report 'PASS auth, idempotency, payment, transitions, timeout, race, support, ETA, offline, SSE, cancellation' to the console.
    print(
        # Supply 'PASS auth, idempotency, payment, transitions, timeout, race, support, ETA, offline, SSE, cancellation' as part of the expression above.
        "PASS auth, idempotency, payment, transitions, timeout, race, support, ETA, offline, SSE, cancellation",
        # Supply flush=True as part of the expression above.
        flush=True,
    # Close the multiline expression begun above.
    )


# Run a concurrent end-to-end order and rider load test.
def simulate(n):
    # Set start to time.monotonic().
    start = time.monotonic()
    # Set the shutdown/stop signal to threading.Event().
    stop = threading.Event()

    # Refresh synthetic rider coordinates in the background about every five seconds.
    def motion():
        # Repeat while True remains true.
        while True:
            # Iterate over enumerate(riders), binding each item to (i, r).
            for i, r in enumerate(riders):
                # Execute move(r, i).
                move(r, i)
            # Enter this branch only if stop.wait(5) is true.
            if stop.wait(5):
                # Stop the nearest loop once the current outcome is known.
                break

    # Set t to threading.Thread(target=motion, daemon=True).
    t = threading.Thread(target=motion, daemon=True)
    # Execute t.start().
    t.start()
    # Protect the following operations so failures reach the explicit exception or cleanup branch.
    try:
        # Set the collected order identifiers to set(threads.map(prepare, range(n))).
        ids = set(threads.map(prepare, range(n)))
        # Test invariant: len(ids) == n must hold or this test fails.
        assert len(ids) == n
        # Set the set of uniquely completed orders to set().
        won = set()

        # Accept this rider’s current batch, deliver it, and return completed order IDs.
        def deliver(r):
            # Set batch to offers(r).
            batch = offers(r)
            # Test invariant: len(batch) <= 2 must hold or this test fails.
            assert len(batch) <= 2
            # Set orders to [call(win(r, f), r, {}) for f in batch].
            orders = [call(win(r, f), r, {}) for f in batch]
            # Iterate over orders, binding each item to o.
            for o in orders:
                # Test invariant: o['rider_id'] == r['id'] must hold or this test fails.
                assert o["rider_id"] == r["id"]
                # Exercise the requested order lifecycle transition through the HTTP API.
                status(o, "PICKED_UP", r)
                # Exercise the requested order lifecycle transition through the HTTP API.
                status(o, "DELIVERED", r)
            # Return [o['id'] for o in orders] to the caller.
            return [o["id"] for o in orders]

        # Repeat while won != ids remains true.
        while won != ids:
            # Test invariant: time.monotonic() - start < 120 must hold or this test fails.
            assert time.monotonic() - start < 120, len(won)
            # Iterate over threads.map(deliver, riders), binding each item to group.
            for group in threads.map(deliver, riders):
                # Iterate over group, binding each item to i.
                for i in group:
                    # Test invariant: i in ids and i not in won must hold or this test fails.
                    assert i in ids and i not in won
                    # Execute won.add(i).
                    won.add(i)
            # Pause the test/polling loop for 0.15 seconds.
            time.sleep(0.15)
        # Report f'PASS {n} delivered, 100 riders, {time.monotonic() - start:.2f}s, no duplicate wins' to the console.
        print(
            # Supply f'PASS {n} delivered, 100 riders, {time.monotonic() - start:.2f}s, no duplicate wins' as part of the expression above.
            f"PASS {n} delivered, 100 riders, {time.monotonic()-start:.2f}s, no duplicate wins"
        # Close the multiline expression begun above.
        )
    # Run cleanup even after a failure.
    finally:
        # Execute stop.set().
        stop.set()
        # Execute t.join().
        t.join()


# Enter this branch only if __name__ == '__main__' is true.
if __name__ == "__main__":
    # Open TestClient(main.app), ThreadPoolExecutor(10) and clean it up on exit.
    with TestClient(main.app) as client, ThreadPoolExecutor(10) as threads:
        # Send the API test request for 'eval/actors' and require its expected status. Store the result in seed.
        seed = call(
            # Supply 'eval/actors' as part of the expression above.
            "eval/actors",
            # Supply dict as part of the expression above.
            body=dict(
                # Supply riders=100 as part of the expression above.
                riders=100,
                # Supply restaurants=1 as part of the expression above.
                restaurants=1,
                # Supply customers=2 as part of the expression above.
                customers=2,
                # Supply near=dict(lat=17.4, lng=78.45) as part of the expression above.
                near=dict(lat=17.4, lng=78.45),
                # Supply rider_capacity=2 as part of the expression above.
                rider_capacity=2,
            # Close the multiline expression begun above.
            ),
        # Close the multiline expression begun above.
        )
        # Set riders to seed['riders'].
        riders = seed["riders"]
        # Set the restaurant row or restaurant test credential to seed['restaurants'][0].
        shop = seed["restaurants"][0]
        # Set (customer, other) to seed['customers'].
        customer, other = seed["customers"]
        # Execute checks().
        checks()
        # Execute simulate(int(sys.argv[1]) if len(sys.argv) > 1 else 200).
        simulate(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
