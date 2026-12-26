# Document this module or function without affecting the business logic.
"""Plan compatible two-drop trips and detect saturation around a pickup."""

# Import km from store for use by this module.
from store import km


# Group compatible active orders into ordered restaurant and destination stops.
def trip(q, rider):
    # Read o.id,o.restaurant,o.lat,o.lng,o.status,a.lat AS x,a.lng AS y from orders with the supplied filters, without changing data. Consume all result rows. Store the result in rows.
    rows = q(
        # Continue: Read o.id,o.restaurant,o.lat,o.lng,o.status,a.lat AS x,a.lng AS y from orders with the supplied filters, without changing data. Consume all result rows. Store the result in rows.
        """SELECT o.id,o.restaurant,o.lat,o.lng,o.status,a.lat AS x,a.lng AS y
 FROM orders o JOIN actors a ON a.id=o.restaurant
 WHERE o.rider=? AND o.status IN ('READY','PICKED_UP') ORDER BY o.updated,o.id""",
        # Supply rider as part of the expression above.
        rider,
    # Continue: Read o.id,o.restaurant,o.lat,o.lng,o.status,a.lat AS x,a.lng AS y from orders with the supplied filters, without changing data. Consume all result rows. Store the result in rows.
    ).fetchall()
    # Set the ordered pickup/drop route to [].
    stops = []
    # Repeat while rows remains true.
    while rows:
        # Set first to rows.pop(0).
        first = rows.pop(0)
        # Set group to [first].
        group = [first]
        # Two deliveries can share one kitchen stop if the drops are within 2 km.
        # Iterate over rows, binding each item to b.
        for b in rows:
            # Enter this branch only if first['restaurant'] == b['restaurant'] and km(first['lat'], first['lng'], b['lat'], b['lng']) <= 2 is true.
            if (
                # Supply first['restaurant'] == b['restaurant'] as part of the expression above.
                first["restaurant"] == b["restaurant"]
                # Supply km(first['lat'], first['lng'], b['lat'], b['lng']) <= 2 as part of the expression above.
                and km(first["lat"], first["lng"], b["lat"], b["lng"]) <= 2
            # Continue: Enter this branch only if first['restaurant'] == b['restaurant'] and km(first['lat'], first['lng'], b['lat'], b['lng']) <= 2 is true.
            ):
                # Execute group.append(b).
                group.append(b)
                # Execute rows.remove(b).
                rows.remove(b)
                # Stop the nearest loop once the current outcome is known.
                break
        # Execute group.sort(key=lambda o: km(o['x'], o['y'], o['lat'], o['lng'])).
        group.sort(key=lambda o: km(o["x"], o["y"], o["lat"], o["lng"]))
        # Set pending to [o['id'] for o in group if o['status'] == 'READY'].
        pending = [o["id"] for o in group if o["status"] == "READY"]
        # Enter this branch only if pending is true.
        if pending:
            # Execute stops.append(dict(kind='pickup', order_ids=pending, lat=first['x'], lng=first['y'])).
            stops.append(
                # Supply dict(kind='pickup', order_ids=pending, lat=first['x'], lng=first['y']) as part of the expression above.
                dict(kind="pickup", order_ids=pending, lat=first["x"], lng=first["y"])
            # Close the multiline expression begun above.
            )
        # Iterate over group, binding each item to o.
        for o in group:
            # Execute stops.append(dict(kind='drop', order_ids=[o['id']], lat=o['lat'], lng=o['lng'])).
            stops.append(
                # Supply dict(kind='drop', order_ids=[o['id']], lat=o['lat'], lng=o['lng']) as part of the expression above.
                dict(kind="drop", order_ids=[o["id"]], lat=o["lat"], lng=o["lng"])
            # Close the multiline expression begun above.
            )
    # Return the ordered pickup/drop route to the caller.
    return stops


# Identify a kitchen with at least three currently due dispatch jobs.
def surge(q, shop, now):
    # Count unsatisfied orders at one kitchen, excluding reserved slots.
    # Return q('SELECT count(*) AS n FROM jobs j JOIN orders o ON j.order_id=o.id\n WHERE o.restaurant=? AND j.due<=?', shop, now).fetchone()['n'… to the caller.
    return (
        # Supply q as part of the expression above.
        q(
            # Continue: Return q('SELECT count(*) AS n FROM jobs j JOIN orders o ON j.order_id=o.id\n WHERE o.restaurant=? AND j.due<=?', shop, now).fetchone()['n'… to the caller.
            """SELECT count(*) AS n FROM jobs j JOIN orders o ON j.order_id=o.id
 WHERE o.restaurant=? AND j.due<=?""",
            # Supply shop as part of the expression above.
            shop,
            # Supply now as part of the expression above.
            now,
        # Supply 'n' as part of the expression above.
        ).fetchone()["n"]
        # Supply 3 as part of the expression above.
        >= 3
    # Close the multiline expression begun above.
    )
