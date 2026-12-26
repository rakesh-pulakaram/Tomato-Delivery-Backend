# Document this module or function without affecting the business logic.
"""Exercise one synthetic delivery on your own evaluation deployment."""

# Load sys, time, uuid, hmac, json, httpx for the operations in this module.
import sys, time, uuid, hmac, json, httpx

# Set base to sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:8000'.
base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
# Open httpx.Client(base_url=base, timeout=90, trust_env=not base.startswith('http://127.0.0.1:')) and clean it up on exit.
with httpx.Client(
    # Supply trust_env=not base.startswith('http://127.0.0.1:') as part of the expression above.
    base_url=base, timeout=90, trust_env=not base.startswith("http://127.0.0.1:")
# Supply c as part of the expression above.
) as c:

    # Send a test request and assert its expected HTTP status.
    def call(path, actor=None, body=None, **kw):
        # Set headers to kw.pop('headers', {}).
        headers = kw.pop("headers", {})
        # Enter this branch only if actor is true.
        if actor:
            # Set headers['Authorization'] to 'Bearer ' + actor['token'].
            headers["Authorization"] = "Bearer " + actor["token"]
        # Set response to c.request('GET' if body is None else 'POST', path, headers=headers, json=body, **kw).
        response = c.request(
            # Supply 'GET' if body is None else 'POST' as part of the expression above.
            "GET" if body is None else "POST", path, headers=headers, json=body, **kw
        # Close the multiline expression begun above.
        )
        # Execute response.raise_for_status().
        response.raise_for_status()
        # Return response.json() to the caller.
        return response.json()

    # Test invariant: call('/health')['demo'] must hold or this test fails.
    assert call("/health")["demo"]
    # Test invariant: c.get('/docs').status_code == 200 must hold or this test fails.
    assert c.get("/docs").status_code == 200
    # Test invariant: '/api/orders' in call('/openapi.json')['paths'] must hold or this test fails.
    assert "/api/orders" in call("/openapi.json")["paths"]
    # Set the synthetic test location to {'lat': 17.36, 'lng': 78.47}.
    point = {"lat": 17.36, "lng": 78.47}
    # Send the API test request for '/api/eval/actors' and require its expected status. Store the result in seed.
    seed = call(
        # Supply '/api/eval/actors' as part of the expression above.
        "/api/eval/actors",
        # Supply body=dict(riders=1, customers=1, restaurants=1, near=point, rider_capacity=2) as part of the expression above.
        body=dict(riders=1, customers=1, restaurants=1, near=point, rider_capacity=2),
    # Close the multiline expression begun above.
    )
    # Set (r, shop, buyer) to [seed[k][0] for k in ('riders', 'restaurants', 'customers')].
    r, shop, buyer = [seed[k][0] for k in ("riders", "restaurants", "customers")]
    # Set rp to '/api/riders/' + r['id'].
    rp = "/api/riders/" + r["id"]
    # Send the API test request for rp + '/location' and require its expected status.
    call(rp + "/location", r, point)
    # Send the API test request for '/api/orders' and require its expected status. Store the result in o.
    o = call(
        # Supply '/api/orders' as part of the expression above.
        "/api/orders",
        # Supply buyer as part of the expression above.
        buyer,
        # Supply dict(restaurant_id=shop['id'], total=175, delivery=dict(lat=17.37, lng=78.49)) as part of the expression above.
        dict(restaurant_id=shop["id"], total=175, delivery=dict(lat=17.37, lng=78.49)),
        # Supply headers={'Idempotency-Key': uuid.uuid4().hex} as part of the expression above.
        headers={"Idempotency-Key": uuid.uuid4().hex},
    # Close the multiline expression begun above.
    )
    # Set path to '/api/orders/' + o['id'].
    path = "/api/orders/" + o["id"]
    # Set the exact webhook request bytes to json.dumps(dict(id=uuid.uuid4().hex, type='payment.succeeded', data=dict(order_id=o['id'], amount=175))).encode().
    raw = json.dumps(
        # Supply dict as part of the expression above.
        dict(
            # Supply id=uuid.uuid4().hex as part of the expression above.
            id=uuid.uuid4().hex,
            # Supply type='payment.succeeded' as part of the expression above.
            type="payment.succeeded",
            # Supply data=dict(order_id=o['id'], amount=175) as part of the expression above.
            data=dict(order_id=o["id"], amount=175),
        # Close the multiline expression begun above.
        )
    # Continue: Set the exact webhook request bytes to json.dumps(dict(id=uuid.uuid4().hex, type='payment.succeeded', data=dict(order_id=o['id'], amount=175))).encode().
    ).encode()
    # Set t to str(int(time.time())).
    t = str(int(time.time()))
    # Set sign to hmac.digest(b'whsec_aiopen_r2_test', t.encode() + b'.' + raw, 'sha256').hex().
    sign = hmac.digest(b"whsec_aiopen_r2_test", t.encode() + b"." + raw, "sha256").hex()
    # Execute c.post('/api/payments/webhook', content=raw, headers={'Content-Type': 'application/json', 'X-Signature': f't={t},v1={sign}'}).raise_….
    c.post(
        # Supply '/api/payments/webhook' as part of the expression above.
        "/api/payments/webhook",
        # Supply content=raw as part of the expression above.
        content=raw,
        # Supply headers={'Content-Type': 'application/json', 'X-Signature': f't={t},v1={sign}'} as part of the expression above.
        headers={"Content-Type": "application/json", "X-Signature": f"t={t},v1={sign}"},
    # Continue: Execute c.post('/api/payments/webhook', content=raw, headers={'Content-Type': 'application/json', 'X-Signature': f't={t},v1={sign}'}).raise_….
    ).raise_for_status()
    # Iterate over ('ACCEPTED', 'READY'), binding each item to status.
    for status in ("ACCEPTED", "READY"):
        # Send the API test request for path + '/status' and require its expected status.
        call(path + "/status", shop, dict(status=status))
    # Iterate over range(40), binding each item to _.
    for _ in range(40):
        # Set offers to call(rp + '/offers', r)['offers'].
        offers = call(rp + "/offers", r)["offers"]
        # Set the request fingerprint or current offer to next((v for v in offers if v['order_id'] == o['id']), None).
        f = next((v for v in offers if v["order_id"] == o["id"]), None)
        # Enter this branch only if f is true.
        if f:
            # Stop the nearest loop once the current outcome is known.
            break
        # Pause the test/polling loop for 0.25 seconds.
        time.sleep(0.25)
    # Test invariant: f must hold or this test fails.
    assert f, "No offer. Run on an idle evaluation instance."
    # Send the API test request for rp + '/offers/' + f['offer_id'] + '/accept' and require its expected status.
    call(rp + "/offers/" + f["offer_id"] + "/accept", r, {})
    # Send the API test request for path + '/status' and require its expected status.
    call(path + "/status", r, {"status": "PICKED_UP"})
    # Open c.stream('GET', path + '/track', headers={'Authorization': 'Bearer ' + buyer['token']}) and clean it up on exit.
    with c.stream(
        # Supply headers={'Authorization': 'Bearer ' + buyer['token']} as part of the expression above.
        "GET", path + "/track", headers={"Authorization": "Bearer " + buyer["token"]}
    # Supply stream as part of the expression above.
    ) as stream:
        # Execute stream.raise_for_status().
        stream.raise_for_status()
        # Set lines to stream.iter_lines().
        lines = stream.iter_lines()

        # Read and decode the next server-sent event frame.
        def event():
            # Return json.loads(next((v[5:] for v in lines if v.startswith('data:')))) to the caller.
            return json.loads(next(v[5:] for v in lines if v.startswith("data:")))

        # Set before to event().
        before = event()
        # Send the API test request for rp + '/location' and require its expected status.
        call(rp + "/location", r, dict(lat=17.37, lng=78.49))
        # Set after to event().
        after = event()
        # Test invariant: after['eta_minutes'] < before['eta_minutes'] must hold or this test fails.
        assert after["eta_minutes"] < before["eta_minutes"]
    # Test invariant: call('/api/support/ask', buyer, dict(order_id=o['id'], question='Where is my order?'))['status'] == 'PICKED_UP' must hold or this test fails.
    assert (
        # Supply call as part of the expression above.
        call(
            # Supply '/api/support/ask' as part of the expression above.
            "/api/support/ask",
            # Supply buyer as part of the expression above.
            buyer,
            # Supply dict(order_id=o['id'], question='Where is my order?') as part of the expression above.
            dict(order_id=o["id"], question="Where is my order?"),
        # Supply 'status' as part of the expression above.
        )["status"]
        # Supply 'PICKED_UP' as part of the expression above.
        == "PICKED_UP"
    # Close the multiline expression begun above.
    )
    # Test invariant: call(path + '/status', r, dict(status='DELIVERED'))['status'] == 'DELIVERED' must hold or this test fails.
    assert call(path + "/status", r, dict(status="DELIVERED"))["status"] == "DELIVERED"
    # Report 'PASS HTTP health, docs, actors, signed webhook, dispatch, live SSE movement, ETA, support, delivery' to the console.
    print(
        # Supply 'PASS HTTP health, docs, actors, signed webhook, dispatch, live SSE movement, ETA, support, delivery' as part of the expression above.
        "PASS HTTP health, docs, actors, signed webhook, dispatch, live SSE movement, ETA, support, delivery"
    # Close the multiline expression begun above.
    )
