# Twenty-minute practice walkthrough

## 0–3 minutes | Demonstrate the flow
Start the demo and open /docs. Explain which endpoints belong to the customer, restaurant and rider. The demo accelerates movement. The server derives status from committed rows. An ETA is unknown until the assigned rider is online.

## 3–7 minutes | Payments and states
Walk through create, process and change in main.py. Explain why the same idempotency key for two customers is safe. A unique customer/key pair and body fingerprint prevent duplicates and conflicting retries. The provider signs the exact bytes. Whitespace changes invalidate a signature. Reject timestamps outside five minutes. Recording the event and marking the order paid commit together. A second event for a paid order cannot change it again. Restaurant acceptance remains a separate action.

## 7–12 minutes | Dispatch race
READY and a jobs row commit together. The worker reads due jobs outside the HTTP request. If it crashes before commit, the job remains. If it crashes after commit, the offer and deadline are already stored. A partial unique index enforces one live offer or winner per order. Every open, unexpired offer reserves a slot. Accept replaces that reservation with an active order. At capacity two, one current job plus one reservation means zero free slots.

Two accept requests arrive at once. SQLite BEGIN IMMEDIATE or a PostgreSQL transaction advisory lock serializes writers. The second sees WON and fails. A conditional update also requires an unassigned READY order. A request at exactly 30 seconds fails even if the worker has not cleaned up. A timed-out rider is skipped for the next minute. A due job with no eligible rider retries in a second.

## 12–16 minutes | Scaling
100 riders at five-second intervals average 20 updates per second. One mutable indexed row per rider prevents unlimited GPS history. The worker narrows latitude, excludes stale rows at 60 seconds and checks exact Haversine distance within the configured radius (normally five kilometres). ETA uses 20 km/h, with two minutes for pickup before collection. It is a straight-line estimate.

Tradeoffs include serialized writes, scanning a latitude strip and per-subscriber database polling. For larger fleets use PostGIS or Redis GEO, lock the specific rider and order rows in a fixed order, claim jobs with SKIP LOCKED and fan out committed changes. Recheck capacity under the rider lock. The current app does not implement those scale-out changes.

## 16–20 minutes | Evidence
Show simulate.py, the race assertions and TESTS.txt. Explain why local times cannot predict a cold cloud deployment. Show support.py. Intent classification is local and trained on a small vocabulary. A stage is evidence of what is pending. It cannot prove traffic or a restaurant problem. Show the customer ownership check and the admin delay view. Explain the difference between rate limiting and idempotency.

## Bonus follow-up questions

Why can two orders share a route? The route planner groups two active deliveries with a common restaurant and nearby drop points. It emits a single pickup with both order IDs and sorts the drops by distance from the kitchen. This is a heuristic, with no road traffic data. Both offers reserve capacity individually.

What does surge change? At least three due jobs at a kitchen increase the radius by half, so the default becomes 7.5 kilometres. Retry time drops to 400 milliseconds. Equal distances favor riders with less work. The nearest eligible candidate remains first. Rate limits live in one process. A shared counter would be needed for multiple web instances.

## V3 demo talking points

**Why a replay table?** Storing decision evidence in the same transaction as the offer lets an operator explain what was true at selection time. Querying live rider state later could give a misleading answer. Per-order sequence numbers establish ordering even if timestamps coincide.

**What if the nearest rider declines?** The authenticated decline endpoint releases that reservation, moves the queue deadline to now, writes a DECLINED event, and leaves subsequent selection to the worker. The cooldown avoids immediately offering to the same rider.

**What if a rider goes offline?** Explicit sign-off releases unaccepted offers; the same transaction records why. Accepted work stays assigned so two people cannot collect one delivery. Stale GPS results in no ETA rather than an invented location.

**What does the recovery lab prove?** On a separate in-memory database, 100 initial offers use 50 of 60 two-slot riders. Removing ten of those riders affects 20 offers. The worker algorithm offers to the remaining spare capacity. Zero duplicate offers and two maximum reservations demonstrate the reservation invariant for this specific scenario. It does not prove cloud performance.

**What would you optimize for 50,000 orders a day?** Measure peak requests and p95 dispatch delay, then partition scheduling by region, reduce global write contention, and add a persistent multi-worker distributed queue. Preserve atomic reservation and unique active-offer constraints.

**What is original about your demo?** The operator can inspect why a real decision was taken, then reproduce a controlled fault scenario with the actual matching code. Explain the policy and limitations honestly; no guarantee of uniqueness against other submissions.
