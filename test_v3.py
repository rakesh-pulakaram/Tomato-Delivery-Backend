# Document this module or function without affecting the business logic.
"""Regression tests covering the new audit, sign-off, decline and metrics contracts."""

# Load time for the operations in this module.
import time
# Import ThreadPoolExecutor from concurrent.futures for use by this module.
from concurrent.futures import ThreadPoolExecutor
# Import TestClient from fastapi.testclient for use by this module.
from fastapi.testclient import TestClient

# Load simulate for the operations in this module.
import simulate as s
# Import read_history from history for use by this module.
from history import read_history
# Import tx from store for use by this module.
from store import tx

# Open TestClient(s.main.app), ThreadPoolExecutor(4) and clean it up on exit.
with TestClient(s.main.app) as c, ThreadPoolExecutor(4) as pool:
    # Set s.client to c.
    s.client = c
    # Send the API test request for 'eval/actors' and require its expected status. Store the result in values.
    values = s.call("eval/actors", body=dict(riders=3, customers=2, restaurants=1,
                    # Supply near=dict(lat=17.4, lng=78.45) as part of the expression above.
                    near=dict(lat=17.4, lng=78.45), rider_capacity=1))
    # Set (s.customer, other) to values['customers'].
    s.customer, other = values["customers"]
    # Set s.shop to values['restaurants'][0].
    s.shop = values["restaurants"][0]
    # Set (a, b, d) to values['riders'].
    a, b, d = values["riders"]
    # Iterate over zip((a, b, d), (0, 10, 20)), binding each item to (r, x).
    for r, x in zip((a,b,d),(0,10,20)):
        # Execute s.move(r, x).
        s.move(r, x)

    # Set the current order identifier to s.prepare('replay').
    oid = s.prepare("replay")
    # Set path to f'orders/{oid}'.
    path = f"orders/{oid}"
    # Set first to s.wait_offer(a).
    first = s.wait_offer(a)
    # Test invariant: first['order_id'] == oid must hold or this test fails.
    assert first["order_id"] == oid
    # Send the API test request for path + '/replay' and require its expected status.
    s.call(path + "/replay", other, expected=403)
    # Send the API test request for path + '/replay' and require its expected status.
    s.call(path + "/replay", expected=401)
    # Send the API test request for path + '/replay' and require its expected status. Store the result in initial.
    initial = s.call(path + "/replay", s.shop)
    # Test invariant: [e['kind'] for e in initial['events']][:4] == ['PLACED', 'PAID', 'ACCEPTED', 'READY'] must hold or this test fails.
    assert [e["kind"] for e in initial["events"]][:4] == ["PLACED","PAID","ACCEPTED","READY"]
    # Set decision to initial['events'][-1].
    decision = initial["events"][-1]
    # Test invariant: decision['kind'] == 'OFFERED' must hold or this test fails.
    assert decision["kind"] == "OFFERED"
    # Test invariant: decision['detail']['selected'] == a['id'][:8] must hold or this test fails.
    assert decision["detail"]["selected"] == a["id"][:8]
    # Test invariant: decision['detail']['counts']['SELECTED'] == 1 must hold or this test fails.
    assert decision["detail"]["counts"]["SELECTED"] == 1
    # Send the API test request for s.route(a) + 'offers/' + first['offer_id'] + '/decline' and require its expected status.
    s.call(s.route(a) + "offers/" + first["offer_id"] + "/decline", b, {}, 403)
    # Send the API test request for s.route(a) + 'offers/' + first['offer_id'] + '/decline' and require its expected status.
    s.call(s.route(a) + "offers/" + first["offer_id"] + "/decline", a, {})
    # Send the API test request for s.win(a, first) and require its expected status.
    s.call(s.win(a, first), a, {}, 409)
    # Set next_offer to s.wait_offer(b).
    next_offer = s.wait_offer(b)
    # Test invariant: next_offer['order_id'] == oid must hold or this test fails.
    assert next_offer["order_id"] == oid
    # Send the API test request for s.route(b) + 'offline' and require its expected status. Store the result in result.
    result = s.call(s.route(b) + "offline", b, {})
    # Test invariant: result == {'online': False, 'released_offers': 1} must hold or this test fails.
    assert result == {"online":False,"released_offers":1}
    # Send the API test request for s.win(b, next_offer) and require its expected status.
    s.call(s.win(b, next_offer), b, {}, 409)
    # Set final to s.wait_offer(d).
    final = s.wait_offer(d)
    # Test invariant: final['order_id'] == oid must hold or this test fails.
    assert final["order_id"] == oid
    # Send the API test request for s.win(d, final) and require its expected status.
    s.call(s.win(d, final), d, {})
    # Exercise the requested order lifecycle transition through the HTTP API.
    s.status(dict(id=oid), "PICKED_UP", d)
    # Set before to s.call(path, s.customer)['eta_minutes'].
    before = s.call(path, s.customer)["eta_minutes"]
    # Send the API test request for s.route(d) + 'location' and require its expected status.
    s.call(s.route(d)+"location", d, dict(lat=17.421,lng=78.48))
    # Test invariant: s.call(path, s.customer)['eta_minutes'] < before must hold or this test fails.
    assert s.call(path, s.customer)["eta_minutes"] < before
    # Exercise the requested order lifecycle transition through the HTTP API.
    s.status(dict(id=oid), "DELIVERED", d)
    # Send the API test request for path + '/replay?after=' + str(initial['next_after']) and require its expected status. Store the result in tail.
    tail = s.call(path + "/replay?after=" + str(initial["next_after"]), s.shop)
    # Set kinds to [event['kind'] for event in tail['events']].
    kinds = [event["kind"] for event in tail["events"]]
    # Iterate over ['DECLINED', 'RIDER_OFFLINE', 'ASSIGNED', 'ETA', 'PICKED_UP', 'DELIVERED'], binding each item to k.
    for k in ["DECLINED","RIDER_OFFLINE","ASSIGNED","ETA","PICKED_UP","DELIVERED"]:
        # Test invariant: k in kinds must hold or this test fails.
        assert k in kinds, kinds
    # Test invariant: tail['events'][-1]['detail']['minutes'] == 0 must hold or this test fails.
    assert tail["events"][-1]["detail"]["minutes"] == 0
    # Test invariant: all((e['seq'] == initial['next_after'] + i + 1 for i, e in enumerate(tail['events']))) must hold or this test fails.
    assert all(e["seq"] == initial["next_after"]+i+1 for i,e in enumerate(tail["events"]))
    # Test invariant: s.call(path + '/replay?after=' + str(tail['next_after']), s.shop)['events'] == [] must hold or this test fails.
    assert s.call(path + "/replay?after=" + str(tail["next_after"]), s.shop)["events"] == []
    # Read events from a new transaction to verify audit persistence.
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Test invariant: read_history(q, oid)['next_after'] == tail['next_after'] must hold or this test fails.
        assert read_history(q, oid)["next_after"] == tail["next_after"]
        # Set count to q('SELECT count(*) AS n FROM orders').fetchone()['n'].
        count = q("SELECT count(*) AS n FROM orders").fetchone()["n"]
    # Report 'PASS replay evidence, cursor, ownership, decline, sign-off, reassignment, ETA and persistence' to the console.
    print("PASS replay evidence, cursor, ownership, decline, sign-off, reassignment, ETA and persistence")

    # Send the API test request for 'demo/recovery' and require its expected status. Store the result in lab.
    lab = s.call("demo/recovery")
    # Test invariant: lab['before'] == lab['after'] == 100 must hold or this test fails.
    assert lab["before"] == lab["after"] == 100
    # Test invariant: lab['affected'] == lab['recovered'] == 20 must hold or this test fails.
    assert lab["affected"] == lab["recovered"] == 20
    # Test invariant: lab['peak_reservations'] == 2 and lab['duplicate_offers'] == 0 must hold or this test fails.
    assert lab["peak_reservations"] == 2 and lab["duplicate_offers"] == 0
    # Iterate over 'examples' from lab, binding each item to example.
    for example in lab["examples"]:
        # Test invariant: [event['kind'] for event in example['events']] == ['OFFERED', 'RIDER_OFFLINE', 'OFFERED'] must hold or this test fails.
        assert [event["kind"] for event in example["events"]] == ["OFFERED","RIDER_OFFLINE","OFFERED"]
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Test invariant: q('SELECT count(*) AS n FROM orders').fetchone()['n'] == count must hold or this test fails.
        assert q("SELECT count(*) AS n FROM orders").fetchone()["n"] == count
    # Report 'PASS 100-order isolated recovery, 20 reoffered, zero duplicate offers, maximum two reservations' to the console.
    print("PASS 100-order isolated recovery, 20 reoffered, zero duplicate offers, maximum two reservations")

    # Send the API test request for 'demo/metrics' and require its expected status. Store the result in metrics.
    metrics = s.call("demo/metrics")
    # Test invariant: metrics['orders']['DELIVERED'] == 1 and metrics['released_offers'] == 2 must hold or this test fails.
    assert metrics["orders"]["DELIVERED"] == 1 and metrics["released_offers"] == 2
    # Test invariant: metrics['p95_ms'] >= 0 and metrics['sample_count'] > 0 must hold or this test fails.
    assert metrics["p95_ms"] >= 0 and metrics["sample_count"] > 0
    # Send the API test request for 'admin/metrics' and require its expected status.
    s.call("admin/metrics", other, expected=403)
    # Set the synthetic administrator credential to dict(token=s.main.token('ops', 'admin')).
    admin = dict(token=s.main.token("ops", "admin"))
    # Test invariant: s.call('admin/metrics', admin)['released_offers'] == 2 must hold or this test fails.
    assert s.call("admin/metrics", admin)["released_offers"] == 2
    # Set saved to s.main.evaluation.
    saved = s.main.evaluation
    # Protect the following operations so failures reach the explicit exception or cleanup branch.
    try:
        # Set s.main.evaluation to False.
        s.main.evaluation = False
        # Send the API test request for 'demo/recovery' and require its expected status.
        s.call("demo/recovery", expected=404)
        # Send the API test request for 'demo/metrics' and require its expected status.
        s.call("demo/metrics", expected=404)
    # Run cleanup even after a failure.
    finally:
        # Set s.main.evaluation to saved.
        s.main.evaluation = saved
    # Report 'PASS operational metrics, administrator access, evaluation gates' to the console.
    print("PASS operational metrics, administrator access, evaluation gates")

    # Start a second order with a new available rider to test competing mutations.
    # Set another to s.prepare('decline-race').
    another = s.prepare("decline-race")
    # The nearest eligible rider is a, but the dispatcher may prefer another fresh rider if coordinates changed.
    # Set available to None.
    available = None
    # Iterate over range(100), binding each item to _.
    for _ in range(100):
        # Iterate over (a, d), binding each item to rider.
        for rider in (a, d):
            # Set found to next((f for f in s.offers(rider) if f['order_id'] == another), None).
            found = next((f for f in s.offers(rider) if f["order_id"] == another), None)
            # Enter this branch only if found is true.
            if found:
                # Set available to (rider, found).
                available = (rider, found)
                # Stop the nearest loop once the current outcome is known.
                break
        # Enter this branch only if available is true.
        if available:
            # Stop the nearest loop once the current outcome is known.
            break
        # Pause the test/polling loop for 0.05 seconds.
        time.sleep(0.05)
    # Exactly one offer must exist for this order before starting the race.
    # Test invariant: available is not None must hold or this test fails.
    assert available is not None
    # Set (rider, found) to available.
    rider, found = available
    # Both requests address the same reservation and use the same authenticated actor.
    # Set prefix to '/api/' + s.route(rider) + 'offers/' + found['offer_id'].
    prefix = "/api/" + s.route(rider) + "offers/" + found["offer_id"]
    # Set headers to {'Authorization': 'Bearer ' + rider['token']}.
    headers = {"Authorization": "Bearer " + rider["token"]}
    # The transactional writer lock makes one action succeed and the other conflict.
    # Set future_accept to pool.submit(c.post, prefix + '/accept', headers=headers).
    future_accept = pool.submit(c.post, prefix + "/accept", headers=headers)
    # Set future_decline to pool.submit(c.post, prefix + '/decline', headers=headers).
    future_decline = pool.submit(c.post, prefix + "/decline", headers=headers)
    # Test invariant: sorted([future_accept.result().status_code, future_decline.result().status_code]) == [200, 409] must hold or this test fails.
    assert sorted([future_accept.result().status_code, future_decline.result().status_code]) == [200, 409]
    # Confirm only one of those two mutation events was committed.
    # Set race_events to s.call('orders/' + another + '/replay', s.shop)['events'].
    race_events = s.call("orders/" + another + "/replay", s.shop)["events"]
    # Test invariant: sum((e['kind'] in ('ASSIGNED', 'DECLINED') for e in race_events)) == 1 must hold or this test fails.
    assert sum(e["kind"] in ("ASSIGNED", "DECLINED") for e in race_events) == 1
    # Cancel the test order to release any residual reservation.
    # Exercise the requested order lifecycle transition through the HTTP API.
    s.status(dict(id=another), "CANCELLED", s.shop)
    # Report 'PASS concurrent accept-vs-decline, one committed mutation' to the console.
    print("PASS concurrent accept-vs-decline, one committed mutation")

    # A forced exception inside a write transaction must roll back its audit event.
    # Import log_event from history for use by this module.
    from history import log_event
    # Protect the following operations so failures reach the explicit exception or cleanup branch.
    try:
        # Open tx() and clean it up on exit.
        with tx() as q:
            # Persist 'SHOULD_ROLL_BACK' in the order’s audit trail before committing.
            log_event(q, another, "SHOULD_ROLL_BACK")
            # Stop this path by raising RuntimeError('forced rollback').
            raise RuntimeError("forced rollback")
    # Handle RuntimeError errors without proceeding as if the operation succeeded.
    except RuntimeError:
        # Continue the current operation.
        pass
    # The read transaction must not observe an event that was never committed.
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Test invariant: all((e['kind'] != 'SHOULD_ROLL_BACK' for e in read_history(q, another)['events'])) must hold or this test fails.
        assert all(e["kind"] != "SHOULD_ROLL_BACK" for e in read_history(q, another)["events"])
    # Report 'PASS audit atomicity under forced transaction rollback' to the console.
    print("PASS audit atomicity under forced transaction rollback")
