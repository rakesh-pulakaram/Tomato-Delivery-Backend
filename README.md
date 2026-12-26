# Tomato V3 | Dispatch Control

## First run on Windows

1. Install Python 3.12 with **Add Python to PATH** enabled. Extract the entire ZIP into a writable folder.
2. Double-click **start.bat**. The first run needs internet to download Python dependencies. Keep the black console open. Refresh http://127.0.0.1:8000 once the console says startup complete.
3. Press **Start delivery demo**. Watch the timeline. Ask about the order before and after pickup. The map is schematic and the demo accelerates GPS movement. No real charge or external AI service occurs.
4. Open http://127.0.0.1:8000/docs for Swagger and /health for a database check. Ctrl+C stops the server. To reset local samples, stop the app and rename tomato.db.

Manual start on Windows in the extracted directory

    copy .env.example .env
    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m uvicorn main:app

Linux and macOS can use cp and .venv/bin/python instead. Use a single worker. A fresh random JWT key on restart invalidates old tokens unless you set JWT_SECRET in .env. For an admin token, generate a private key with python -c "import secrets;print(secrets.token_hex(32))", put it in JWT_SECRET, restart and run admin.py in that same environment. Never commit .env.

## Reproduce tests

    .venv\Scripts\python simulate.py
    .venv\Scripts\python simulate.py 300

These run inside FastAPI TestClient on a temporary SQLite file. The first uses 200 orders and 100 riders. The second uses 300 orders and 100 riders. GPS changes approximately every five seconds. Each batch is accepted before delivery to test simultaneous load. The race suite advances the stored deadline to exercise timeout without sleeping 30 seconds. It races 20 requests for one offer and expects one winner. See TESTS.txt. Times are local measurements only.

## API walkthrough

Use Content-Type application/json and Authorization Bearer followed by the actor token. In Swagger Authorize, paste just the token. Seed and webhook requests do not need a bearer token. IDs are strings. Amounts are whole demo rupees. Order fields and cancellation rules below are design choices where the brief left details open.

1. POST /api/eval/actors with {"riders":2,"restaurants":1,"customers":1,"near":{"lat":17.4,"lng":78.45},"rider_capacity":2}. Each group returns id and token, plus capacity for riders. ENABLE_EVAL=true gates test accounts and demo payment. Riders must ping before dispatch.
2. Rider POST /api/riders/{id}/location with {"lat":17.4,"lng":78.45} every five seconds.
3. Customer POST /api/orders with Idempotency-Key header and {"restaurant_id":"REPLACE","total":299,"delivery":{"lat":17.415,"lng":78.48}}. Delivery defaults to the pickup coordinates. Matching retries return the same order. A changed body under the same key gives 409.
4. Provider POST /api/payments/webhook with {"id":"evt-1","type":"payment.succeeded","data":{"order_id":"REPLACE","amount":299}}. X-Signature is t=UNIX_SECONDS,v1=HEX. Sign timestamp, dot and exact raw bytes with HMAC-SHA256 using whsec_aiopen_r2_test. See simulate.py for an independent signer. The customer can alternatively POST /api/demo/pay/{id} to run the mock provider. Payment marks paid. Restaurant acceptance is separate.
5. Restaurant POST /api/orders/{id}/status with {"status":"ACCEPTED"} then READY. Customer can cancel only PLACED. Restaurant or admin can cancel through READY using CANCELLED. Cancellation releases reservations. No refund integration.
6. Rider GET /api/riders/{id}/offers returns offers with offer_id and order_id. POST /api/riders/{id}/offers/{offerId}/accept with an empty body. Assigned rider posts PICKED_UP then DELIVERED to the status endpoint.
7. GET /api/orders/{id} gives status, total, rider_id, location and eta_minutes. Customer GET /api/orders/{id}/track streams SSE data snapshots via authenticated fetch. Reconnect for the latest snapshot. Polling at 500 ms may combine rapid changes. The separate restaurant/admin replay endpoint records dispatch evidence. Terminal status closes the stream.
8. Customer POST /api/support/ask with {"order_id":"REPLACE","question":"Why is it late?"}. Try "Where is my order?" too. Local Naive Bayes selects the intent. The order lookup and stage classifier are explicit Python tools. No model invents traffic or other causes. Admin GET /api/admin/delays lists up to 100 oldest active records.
9. Errors use {"error":{"code":409,"message":"..."}}. The in-memory rate limiter allows 3,000 authenticated requests per identity per minute per process. It resets on restart.

## Free deployment checklist

Create a new public GitHub repository after the brief unlocks. Upload the extracted source at repository root including render.yaml, requirements.txt and index.html. Exclude .env, databases and .venv. Review the code and the competition's publication requirements before uploading. Connect the repository to a Render Blueprint. Check that both plans still show free before creating resources. If unavailable, stop before approving any charge.

The blueprint supplies DATABASE_URL, a generated private JWT_SECRET, the required test webhook key and ENABLE_EVAL=true. It uses one process with a durable database queue. Open /health, /docs and the demo on the public URL before submission. Test the webhook and SSE through the public hostname. Free hosting can sleep after 15 idle minutes and the free database expires after 30 days. Jobs resume on wake. Do not rely on continuous execution during sleep.

This is a competition sandbox. The prescribed signing key is public. Use synthetic data only. Disable evaluation mode, replace the key and implement trusted user enrollment and server-side prices before any real-world use. The UI guided demo and recovery lab require evaluation mode. The route and surge policies are described below. See VIVA.md and the numbered source guide in GUIDE.html.

## Revision 2 • Bonus features

* GET /api/riders/{id}/route with the rider token returns ordered stops. Two active orders at one restaurant with destinations within two kilometres share a pickup. The closer drop comes first. Each order still requires explicit rider acceptance. The tracking estimate includes prior stops. The route is advisory and recomputed after status changes.
* When a kitchen has three or more due jobs, the search expands from 5 to 7.5 km and retries every 0.4 seconds. Exact distance stays first. During surge, equally distant riders with less work win ties. Outside surge, ties favor a rider already heading out. Reservations always count toward capacity.
* Authenticated requests have a rolling rate limit. See limits.py. Evaluation actor creation is intentionally accessible while the evaluation flag is enabled. Only use synthetic data.

## Additional checks

Run these in the extracted project folder after setting up dependencies. Each test uses temporary SQLite by default.

    .venv\Scripts\python.exe extended.py
    .venv\Scripts\python.exe -m pip install playwright
    .venv\Scripts\python.exe -m playwright install chromium
    .venv\Scripts\python.exe browser_test.py

The extended test waits a real 30 seconds. The browser test requires port 8765. For PostgreSQL testing, set TEST_DATABASE_URL to an empty, disposable test database before running simulate.py. The script creates tables and leaves test data there. Use a fresh database per run and clear the variable for SQLite runs.

For Windows verification, a manual GitHub Actions workflow is included. Push the entire extracted folder contents including .github, then select Actions, Windows delivery smoke test, Run workflow on the default branch. It checks start.bat, /health, /docs, the dashboard, OpenAPI and both integration suites. No workflow is triggered by pushing. You can also run everything directly on your Windows laptop.

## Verify your deployed link

From the project folder with dependencies installed, replace the example address below with your own evaluation URL. This creates three synthetic actors and one paid mock order. Run it on an idle evaluation instance with the prescribed webhook key and ENABLE_EVAL=true. It will fail if another available rider takes the test offer.

    .venv\Scripts\python.exe live_check.py https://your-app.onrender.com

Omit the URL to check a running local server on port 8000. This verifies HTTP, Swagger, an independent signed webhook, the rider offer, an open SSE connection while the rider moves, a decreasing ETA, support and delivery. It does not run the company's private tests.

## V3 — Dispatch Control

The V3 archive keeps V2's required routes and status codes. The console now combines live tracking, operational counters, a chronological dispatch audit, and an isolated recovery lab.

### Try the new features
1. Start the local service and open the console. Press **Start delivery demo**. The metrics refresh every three seconds.
2. Open **Dispatch replay** while the demo runs. Select an **Offer created** event. Its candidate table explains exact distance, previously reserved capacity, cooldown, and lower-ranked riders. The winning rider is always included even if the table sample is capped. Counts cover the complete fresh latitude-band scan; offline riders and rows outside the latitude band are not included. This is an evidence record, not a rerun of current DB state.
3. Select an ETA event to see the estimate recorded after assignment, status updates, or location changes. Explicit sign-off records unavailable ETA for assigned orders. A passive stale heartbeat changes live ETA but does not itself append a replay event.
4. Press **Run recovery scenario**. The actual dispatcher creates 100 open offers using 60 synthetic riders, then releases offers from the ten closest riders that sign off before acceptance. It reruns the queue assignment; 20 affected orders are reoffered without exceeding two reservations per rider. Inspect each affected order's real events. This uses an isolated in-memory database (not the live queue, not an HTTP load benchmark); results are cached per process.
5. Swagger lists both original and new endpoints. The guided checkout and metrics are for synthetic evaluation only.

### New optional endpoints

| Method and path | Authorization | Result |
|---|---|---|
| GET /api/orders/{id}/replay?after=0 | Owning restaurant or admin | Up to 200 ordered events, next_after cursor, has_more |
| POST /api/riders/{id}/offers/{offerId}/decline | The offered rider or admin | Atomic release and immediate retry; expired or unavailable offers return 409 |
| POST /api/riders/{id}/offline | Rider or admin | Marks offline, releases all unaccepted offers, and queues immediate retries |
| GET /api/admin/metrics | Admin | Database counters and recent per-process HTTP timing |
| GET /api/demo/metrics | Evaluation mode | Aggregate demo-only metrics |
| GET /api/demo/recovery | Evaluation mode | Isolated 100-order recovery report and per-order audit |

All new business events are committed with the corresponding order, offer or location transaction. A failed transaction does not publish an event. Sequence numbers are increasing per order. To fetch the rest of a long replay, pass next_after as after. Earlier V2 orders have no retroactive history; new events are captured when V3 runs. Audit rows are retained indefinitely in the demo; production should implement access controls and retention rules. Candidate IDs are abbreviated for display.

### Monitoring and dispatch choices

- The nearest eligible rider remains first by exact great-circle distance. During surge the search radius expands and workload breaks ties. Accepted orders and live reservations both count toward capacity. Declining, expiring or explicitly signing off releases an unaccepted reservation. Signed-off riders must ping again to become available.
- An already accepted order is never silently reassigned after a location outage, because that could give two riders the same food. Live tracking returns an unavailable ETA until a fresh ping. Real-world handover would need an explicit operator workflow.
- The ETA assumes 20 km/h and estimated stop delays, not traffic data.
- HTTP p95 and errors use the latest 2,000 observations in each process; stream durations measure response setup, not full streaming time. Restart clears metrics samples but not database counters. Due jobs counts currently due work; oldest wait includes all unassigned READY orders.
- No 50,000/day production throughput guarantee follows from the small local load tests. For a real deployment benchmark peak demand, PostgreSQL contention, SSE connection counts, and location-ingestion volume. The global write lock favors correctness over distributed write throughput.

### V3 verification commands (Windows)

    .venv\Scripts\python.exe simulate.py 200
    .venv\Scripts\python.exe simulate.py 300
    .venv\Scripts\python.exe extended.py
    .venv\Scripts\python.exe test_v3.py
    .venv\Scripts\python.exe -m pip install playwright
    .venv\Scripts\python.exe -m playwright install chromium
    .venv\Scripts\python.exe browser_test.py

With the server running on port 8000, run live_check.py separately. See TESTS.txt for the actual checks performed on this revision. GUIDE.html contains a searchable, line-numbered explanation of source files; inline Python, HTML, CSS and JS comments are intended for reading in VS Code. Multiline literals are explained safely outside the string so no documentation changes the runtime value. See VIVA.md for interview prep.

### Optional JavaScript logic smoke test (Node 18+)

Start a fresh idle evaluation server, then run:

    node console_logic_test.js http://127.0.0.1:8000

It invokes the actual frontend handlers using a small DOM stand-in and real HTTP; it creates one synthetic delivery and runs the isolated recovery scenario. It is not a visual browser test, so also run browser_test.py on a machine with Chromium installed.
