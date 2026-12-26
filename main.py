# Document this module or function without affecting the business logic.
"""Tomato HTTP boundary and order lifecycle."""

# Load os, time, threading, asyncio, json, hmac, hashlib, secrets, math, logging for the operations in this module.
import os, time, threading, asyncio, json, hmac, hashlib, secrets, math, logging
# Import asynccontextmanager from contextlib for use by this module.
from contextlib import asynccontextmanager
# Import Literal, Annotated from typing for use by this module.
from typing import Literal, Annotated
# Load jwt for the operations in this module.
import jwt
# Import FastAPI, Depends, Header, Request, HTTPException from fastapi for use by this module.
from fastapi import FastAPI, Depends, Header, Request, HTTPException
# Import HTTPBearer from fastapi.security for use by this module.
from fastapi.security import HTTPBearer
# Import JSONResponse, StreamingResponse, FileResponse from fastapi.responses for use by this module.
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse
# Import StaticFiles from fastapi.staticfiles for use by this module.
from fastapi.staticfiles import StaticFiles
# Import Path from pathlib for use by this module.
from pathlib import Path
# Import RequestValidationError from fastapi.exceptions for use by this module.
from fastapi.exceptions import RequestValidationError
# Import HTTPException from starlette.exceptions for use by this module.
from starlette.exceptions import HTTPException as HTTPError
# Import BaseModel, Field, ConfigDict from pydantic for use by this module.
from pydantic import BaseModel, Field, ConfigDict
# Import tx, init, uid, km from store for use by this module.
from store import tx, init, uid, km
# Import worker, load, release, offline from dispatch for use by this module.
from dispatch import worker, load, release, offline
# Import log_event, read_history, estimate, record_route from history for use by this module.
from history import log_event, read_history, estimate, record_route
# Import observe, summary from metrics for use by this module.
from metrics import observe, summary
# Import trip from routing for use by this module.
from routing import trip
# Import permitted from limits for use by this module.
from limits import permitted
# Import respond from support for use by this module.
from support import respond

# Set the JWT signing key to os.getenv('JWT_SECRET') or secrets.token_hex(32).
key = os.getenv("JWT_SECRET") or secrets.token_hex(32)
# Set the webhook signing secret to os.environ['WEBHOOK_SECRET'].encode().
secret = os.environ["WEBHOOK_SECRET"].encode()
# Set the evaluation-mode flag to os.getenv('ENABLE_EVAL') == 'true'.
evaluation = os.getenv("ENABLE_EVAL") == "true"


# Register this callable: asynccontextmanager.
@asynccontextmanager
# Initialize the database and start the background dispatch loop; stop it at shutdown.
async def lifespan(app):
    # Execute init().
    init()
    # Set the shutdown/stop signal to threading.Event().
    stop = threading.Event()
    # Set the background worker thread to threading.Thread(target=worker, args=(stop,), daemon=True).
    thread = threading.Thread(target=worker, args=(stop,), daemon=True)
    # Execute thread.start().
    thread.start()
    # Execute (yield).
    yield
    # Execute stop.set().
    stop.set()
    # Execute thread.join(3).
    thread.join(3)


# Set app to FastAPI(title='Tomato Dispatch', version='3.0', lifespan=lifespan).
app = FastAPI(title="Tomato Dispatch", version="3.0", lifespan=lifespan)
# Execute app.mount('/static', StaticFiles(directory=Path(__file__).with_name('static')), name='static').
app.mount("/static", StaticFiles(directory=Path(__file__).with_name("static")), name="static")


# Register this callable: app.middleware("http").
@app.middleware("http")
# Measure HTTP response setup time without changing the response.
async def http_metrics(request, call_next):
    # Limit instrumentation to API requests; do not count health/dashboard polls.
    # Set start to time.perf_counter().
    start = time.perf_counter()
    # Set status to 500.
    status = 500
    # Protect the following operations so failures reach the explicit exception or cleanup branch.
    try:
        # Set response to await call_next(request).
        response = await call_next(request)
        # Set status to response.status_code.
        status = response.status_code
        # Return response to the caller.
        return response
    # Run cleanup even after a failure.
    finally:
        # Enter this branch only if request.url.path.startswith('/api/') and (not request.url.path.endswith('/metrics')) is true.
        if request.url.path.startswith("/api/") and not request.url.path.endswith("/metrics"):
            # Execute observe((time.perf_counter() - start) * 1000, status).
            observe((time.perf_counter() - start) * 1000, status)


# Reject an invalid business condition with an HTTP error.
def check(ok, msg="Conflict", code=409):
    # Enter this branch only if not ok is true.
    if not ok:
        # Stop this path by raising HTTPException(code, msg).
        raise HTTPException(code, msg)


# Register this callable: app.exception_handler(HTTPError).
@app.exception_handler(HTTPError)
# Register this callable: app.exception_handler(RequestValidationError).
@app.exception_handler(RequestValidationError)
# Register this callable: app.exception_handler(Exception).
@app.exception_handler(Exception)
# Normalize framework and validation exceptions into the required JSON error envelope.
async def error(req, e):
    # Set code to getattr(e, 'status_code', 422 if isinstance(e, RequestValidationError) else 500).
    code = getattr(
        # Supply 422 if isinstance(e, RequestValidationError) else 500 as part of the expression above.
        e, "status_code", 422 if isinstance(e, RequestValidationError) else 500
    # Close the multiline expression begun above.
    )
    # Set msg to getattr(e, 'detail', 'Invalid request' if code == 422 else 'Server error').
    msg = getattr(e, "detail", "Invalid request" if code == 422 else "Server error")
    # Enter this branch only if code == 500 is true.
    if code == 500:
        # Report 'Request failed' to the console.
        logging.exception("Request failed")
    # Return JSONResponse({'error': {'code': code, 'message': msg}}, status_code=code) to the caller.
    return JSONResponse({"error": {"code": code, "message": msg}}, status_code=code)


# Register this callable: app.get("/", include_in_schema=False).
@app.get("/", include_in_schema=False)
# Serve the local operations console.
def home():
    # Return FileResponse(Path(__file__).with_name('index.html')) to the caller.
    return FileResponse(Path(__file__).with_name("index.html"))


# Register this callable: app.get("/health").
@app.get("/health")
# Check database connectivity and report evaluation availability.
def health():
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Read 1 with the supplied filters, without changing data.
        q("SELECT 1")
    # Return {'ok': True, 'demo': evaluation} to the caller.
    return {"ok": True, "demo": evaluation}


# Issue a signed, time-limited actor credential.
def token(i, role):
    # Return jwt.encode(dict(sub=i, role=role, exp=int(time.time()) + 86400), key, algorithm='HS256') to the caller.
    return jwt.encode(
        # Supply dict(sub=i, role=role, exp=int(time.time()) + 86400) as part of the expression above.
        dict(sub=i, role=role, exp=int(time.time()) + 86400), key, algorithm="HS256"
    # Close the multiline expression begun above.
    )


# Set bearer to HTTPBearer(auto_error=False).
bearer = HTTPBearer(auto_error=False)


# Verify bearer token signature, claims and request rate.
def auth(credentials=Depends(bearer)):
    # Require credentials; otherwise return the specified validation/conflict error.
    check(credentials, "Bearer token required", 401)
    # Protect the following operations so failures reach the explicit exception or cleanup branch.
    try:
        # Set claims to jwt.decode(credentials.credentials, key, algorithms=['HS256'], options={'require': ['sub', 'role', 'exp']}).
        claims = jwt.decode(
            # Supply credentials.credentials as part of the expression above.
            credentials.credentials,
            # Supply key as part of the expression above.
            key,
            # Supply algorithms=['HS256'] as part of the expression above.
            algorithms=["HS256"],
            # Supply options={'require': ['sub', 'role', 'exp']} as part of the expression above.
            options={"require": ["sub", "role", "exp"]},
        # Close the multiline expression begun above.
        )
    # Handle jwt.InvalidTokenError errors without proceeding as if the operation succeeded.
    except jwt.InvalidTokenError:
        # Stop this path by raising HTTPException(401, 'Invalid or expired token').
        raise HTTPException(401, "Invalid or expired token")
    # Require permitted(claims['sub']); otherwise return the specified validation/conflict error.
    check(permitted(claims["sub"]), "Rate limit exceeded", 429)
    # Return claims to the caller.
    return claims


# Set User to Annotated[dict, Depends(auth)].
User = Annotated[dict, Depends(auth)]


# Enforce role and ownership; administrators can manage evaluation actors.
def allow(u, role, i=None):
    # Require u['role'] == 'admin' or (u['role'] == role and (i is None or i == u['sub'])); otherwise return the specified validation/conflict error.
    check(
        # Supply u['role'] == 'admin' or (u['role'] == role and (i is None or i == u['sub'])) as part of the expression above.
        u["role"] == "admin" or (u["role"] == role and (i is None or i == u["sub"])),
        # Supply 'Forbidden' as part of the expression above.
        "Forbidden",
        # Supply 403 as part of the expression above.
        403,
    # Close the multiline expression begun above.
    )


# Validate geographic latitude and longitude ranges.
class Point(BaseModel):
    # Validate lat using ge=-90, le=90.
    lat: float = Field(ge=-90, le=90)
    # Validate lng using ge=-180, le=180.
    lng: float = Field(ge=-180, le=180)


# Validate the evaluation actor counts, initial location and rider capacity.
class Seed(BaseModel):
    # Validate riders using ge=0, le=1000.
    riders: int = Field(ge=0, le=1000)
    # Validate customers using ge=0, le=1000.
    customers: int = Field(ge=0, le=1000)
    # Validate restaurants using ge=0, le=1000.
    restaurants: int = Field(ge=0, le=1000)
    # Declare the expected type for near.
    near: Point
    # Validate rider_capacity using default=2, ge=1, le=20.
    rider_capacity: int = Field(default=2, ge=1, le=20)


# Register this callable: app.post("/api/eval/actors").
@app.post("/api/eval/actors")
# Create synthetic evaluation identities with coordinates and rider capacities.
def actors(s: Seed):
    # Require evaluation; otherwise return the specified validation/conflict error.
    check(evaluation, "Disabled", 404)
    # Set the response object to {}.
    out = {}
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Iterate over ('rider', 'restaurant', 'customer'), binding each item to role.
        for role in ("rider", "restaurant", "customer"):
            # Set group to [].
            group = out[role + "s"] = []
            # Iterate over range(getattr(s, role + 's')), binding each item to _.
            for _ in range(getattr(s, role + "s")):
                # Set i to uid().
                i = uid()
                # Set the current actor row to dict(id=i, token=token(i, role)).
                a = dict(id=i, token=token(i, role))
                # Enter this branch only if role == 'rider' is true.
                if role == "rider":
                    # Set a['capacity'] to s.rider_capacity.
                    a["capacity"] = s.rider_capacity
                # Insert one parameterized row into actors within this transaction.
                q(
                    # Supply 'INSERT INTO actors VALUES(?,?,?,?,?,?)' as part of the expression above.
                    "INSERT INTO actors VALUES(?,?,?,?,?,?)",
                    # Supply i as part of the expression above.
                    i,
                    # Supply role as part of the expression above.
                    role,
                    # Supply s.near.lat as part of the expression above.
                    s.near.lat,
                    # Supply s.near.lng as part of the expression above.
                    s.near.lng,
                    # Supply 0 as part of the expression above.
                    0,
                    # Supply a.get('capacity', 0) as part of the expression above.
                    a.get("capacity", 0),
                # Close the multiline expression begun above.
                )
                # Execute group.append(a).
                group.append(a)
    # Return the response object to the caller.
    return out


# Validate order creation; reject unknown extra fields.
class Order(BaseModel):
    # Set model_config to ConfigDict(extra='forbid').
    model_config = ConfigDict(extra="forbid")
    # Validate restaurant_id using min_length=1, max_length=100.
    restaurant_id: str = Field(min_length=1, max_length=100)
    # Validate total using gt=0, le=10 ** 9, strict=True.
    total: int = Field(gt=0, le=10**9, strict=True)
    # Set delivery to None.
    delivery: Point | None = None


# Fetch one order by ID or report a missing record.
def get(q, id):
    # Read * from orders with the supplied filters, without changing data. Consume the first result. Store the result in o.
    o = q("SELECT * FROM orders WHERE id=?", id).fetchone()
    # Require o; otherwise return the specified validation/conflict error.
    check(o, "Order not found", 404)
    # Return the order row or order response to the caller.
    return o


# Expose the safe, contract-defined subset of an order row.
def public(o):
    # Return {**{k: o[k] for k in ('id', 'status', 'total')}, 'paid': bool(o['paid']), 'rider_id': o['rider'], 'restaurant_id': o['restaurant']} to the caller.
    return {
        # Supply {k: o[k] for k in ('id', 'status', 'total')} as part of the expression above.
        **{k: o[k] for k in ("id", "status", "total")},
        # Supply bool(o['paid']) as part of the expression above.
        "paid": bool(o["paid"]),
        # Supply 'rider_id' as part of the expression above.
        "rider_id": o["rider"],
        # Supply 'restaurant_id' as part of the expression above.
        "restaurant_id": o["restaurant"],
    # Close the multiline expression begun above.
    }


# Register this callable: app.post("/api/orders", status_code=201).
@app.post("/api/orders", status_code=201)
# Insert a new order once per customer idempotency key and identical request body.
def create(
    # Supply Order as part of the expression above.
    body: Order,
    # Supply User as part of the expression above.
    u: User,
    # Supply Annotated[str, Header(alias='Idempotency-Key', min_length=1, max_length=150)] as part of the expression above.
    idem: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=150)],
# Continue: Insert a new order once per customer idempotency key and identical request body.
):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "customer")
    # Require idem.strip(); otherwise return the specified validation/conflict error.
    check(idem.strip(), "Empty key", 422)
    # Set the request fingerprint or current offer to hashlib.sha256(body.model_dump_json().encode()).hexdigest().
    f = hashlib.sha256(body.model_dump_json().encode()).hexdigest()
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Read * from orders with the supplied filters, without changing data. Consume the first result. Store the result in old.
        old = q(
            # Supply 'SELECT * FROM orders WHERE customer=? AND idem=?' as part of the expression above.
            "SELECT * FROM orders WHERE customer=? AND idem=?", u["sub"], idem
        # Continue: Read * from orders with the supplied filters, without changing data. Consume the first result. Store the result in old.
        ).fetchone()
        # Enter this branch only if old is true.
        if old:
            # Require old['fingerprint'] == f; otherwise return the specified validation/conflict error.
            check(old["fingerprint"] == f, "Key reused with different input")
            # Return public(old) to the caller.
            return public(old)
        # Read * from actors with the supplied filters, without changing data. Consume the first result. Store the result in a.
        a = q(
            # Supply "SELECT * FROM actors WHERE id=? AND role='restaurant'" as part of the expression above.
            "SELECT * FROM actors WHERE id=? AND role='restaurant'", body.restaurant_id
        # Continue: Read * from actors with the supplied filters, without changing data. Consume the first result. Store the result in a.
        ).fetchone()
        # Require a; otherwise return the specified validation/conflict error.
        check(a, "Unknown restaurant", 404)
        # Set p to body.delivery or Point(**a).
        p = body.delivery or Point(**a)
        # Set i to uid().
        i = uid()
        # Insert one parameterized row into orders within this transaction.
        q(
            # Supply "INSERT INTO orders VALUES(?,?,?,NULL,?,'PLACED',0,?,?,?,?,?)" as part of the expression above.
            "INSERT INTO orders VALUES(?,?,?,NULL,?,'PLACED',0,?,?,?,?,?)",
            # Supply i as part of the expression above.
            i,
            # Supply u['sub'] as part of the expression above.
            u["sub"],
            # Supply body.restaurant_id as part of the expression above.
            body.restaurant_id,
            # Supply body.total as part of the expression above.
            body.total,
            # Supply p.lat as part of the expression above.
            p.lat,
            # Supply p.lng as part of the expression above.
            p.lng,
            # Supply idem as part of the expression above.
            idem,
            # Supply f as part of the expression above.
            f,
            # Supply time.time() as part of the expression above.
            time.time(),
        # Close the multiline expression begun above.
        )
        # Persist 'PLACED' in the order’s audit trail before committing.
        log_event(q, i, "PLACED")
        # Return public(get(q, i)) to the caller.
        return public(get(q, i))


# Restrict lifecycle status to the supported transitions.
class Change(BaseModel):
    # Declare the expected type for status.
    status: Literal["ACCEPTED", "READY", "PICKED_UP", "DELIVERED", "CANCELLED"]


# Register this callable: app.post("/api/orders/{id}/status").
@app.post("/api/orders/{id}/status")
# Validate lifecycle transition and atomically enqueue work or release reservations.
def change(id: str, b: Change, u: User):
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Set the order row or order response to get(q, id).
        o = get(q, id)
        # Set the selected status or test helper to b.status.
        s = b.status
        # Enter this branch only if s == 'CANCELLED' is true.
        if s == "CANCELLED":
            # Enter this branch only if u['role'] == 'customer' is true.
            if u["role"] == "customer":
                # Check actor role and ownership before changing or disclosing this resource.
                allow(u, "customer", o["customer"])
                # Require o['status'] == 'PLACED'; otherwise return the specified validation/conflict error.
                check(o["status"] == "PLACED", "Too late to cancel")
            # Handle the alternative branch when the earlier condition did not hold.
            else:
                # Check actor role and ownership before changing or disclosing this resource.
                allow(u, "restaurant", o["restaurant"])
                # Require o['status'] in ('PLACED', 'ACCEPTED', 'READY'); otherwise return the specified validation/conflict error.
                check(
                    # Supply o['status'] in ('PLACED', 'ACCEPTED', 'READY') as part of the expression above.
                    o["status"] in ("PLACED", "ACCEPTED", "READY"),
                    # Supply 'Already closed or picked up' as part of the expression above.
                    "Already closed or picked up",
                # Close the multiline expression begun above.
                )
            # Remove matching jobs rows; the WHERE clause limits the change.
            q("DELETE FROM jobs WHERE order_id=?", id)
            # Update offers: set state='VOID' for matching rows.
            q(
                # Supply "UPDATE offers SET state='VOID' WHERE order_id=? AND state IN ('OPEN','WON')" as part of the expression above.
                "UPDATE offers SET state='VOID' WHERE order_id=? AND state IN ('OPEN','WON')",
                # Supply id as part of the expression above.
                id,
            # Close the multiline expression begun above.
            )
            # Update orders: set rider=NULL for matching rows.
            q("UPDATE orders SET rider=NULL WHERE id=?", id)
        # Handle the alternative branch when the earlier condition did not hold.
        else:
            # Set role to 'restaurant' if s in ('ACCEPTED', 'READY') else 'rider'.
            role = "restaurant" if s in ("ACCEPTED", "READY") else "rider"
            # Check actor role and ownership before changing or disclosing this resource.
            allow(u, role, o[role])
            # Require o['paid'] and o['status'] == {'ACCEPTED': 'PLACED', 'READY': 'ACCEPTED', 'PICKED_UP': 'READY', 'DELIVERED': 'PICKED_UP'}[s]; otherwise return the specified validation/conflict error.
            check(
                # Supply o['paid'] as part of the expression above.
                o["paid"]
                # Supply o['status'] as part of the expression above.
                and o["status"]
                # Continue: Require o['paid'] and o['status'] == {'ACCEPTED': 'PLACED', 'READY': 'ACCEPTED', 'PICKED_UP': 'READY', 'DELIVERED': 'PICKED_UP'}[s]; otherwise return the specified validation/conflict error.
                == {
                    # Supply 'ACCEPTED' as part of the expression above.
                    "ACCEPTED": "PLACED",
                    # Supply 'ACCEPTED' as part of the expression above.
                    "READY": "ACCEPTED",
                    # Supply 'PICKED_UP' as part of the expression above.
                    "PICKED_UP": "READY",
                    # Supply 'DELIVERED' as part of the expression above.
                    "DELIVERED": "PICKED_UP",
                # Supply s as part of the expression above.
                }[s],
                # Supply 'Payment or previous step missing' as part of the expression above.
                "Payment or previous step missing",
            # Close the multiline expression begun above.
            )
            # Enter this branch only if role == 'rider' is true.
            if role == "rider":
                # Require o['rider']; otherwise return the specified validation/conflict error.
                check(o["rider"], "No assignment")
            # Enter this branch only if s == 'READY' is true.
            if s == "READY":
                # Insert one parameterized row into jobs within this transaction.
                q("INSERT INTO jobs VALUES(?,?)", id, time.time())
        # Update orders: set status=?,updated=? for matching rows.
        q("UPDATE orders SET status=?,updated=? WHERE id=?", s, time.time(), id)
        # Persist s in the order’s audit trail before committing.
        log_event(q, id, s)
        # Enter this branch only if s == 'DELIVERED' is true.
        if s == "DELIVERED":
            # Persist 'ETA' in the order’s audit trail before committing.
            log_event(q, id, "ETA", minutes=0)
        # Enter this branch only if o['rider'] is true.
        if o["rider"]:
            # Recompute and record route ETAs affected by this rider.
            record_route(q, o["rider"])
        # Return public(get(q, id)) to the caller.
        return public(get(q, id))


# Validate a payment order reference and integer amount.
class Data(BaseModel):
    # Declare the expected type for order_id.
    order_id: str
    # Validate amount using gt=0, strict=True.
    amount: int = Field(gt=0, strict=True)


# Validate the signed payment event payload.
class Event(BaseModel):
    # Validate id using min_length=1, max_length=128.
    id: str = Field(min_length=1, max_length=128)
    # Declare the expected type for type.
    type: Literal["payment.succeeded"]
    # Declare the expected type for data.
    data: Data


# Calculate the payment-provider HMAC over timestamp and exact raw bytes.
def sign(t, raw):
    # Return hmac.digest(secret, str(t).encode() + b'.' + raw, 'sha256').hex() to the caller.
    return hmac.digest(secret, str(t).encode() + b"." + raw, "sha256").hex()


# Verify webhook authenticity, freshness, unique event and amount before marking paid.
def process(e, raw, sig):
    # Protect the following operations so failures reach the explicit exception or cleanup branch.
    try:
        # Set parts to dict((x.strip().split('=', 1) for x in sig.split(','))).
        parts = dict(x.strip().split("=", 1) for x in sig.split(","))
        # Set t to int(parts['t']).
        t = int(parts["t"])
        # Set valid to abs(time.time() - t) <= 300 and hmac.compare_digest(sign(t, raw), parts['v1']).
        valid = abs(time.time() - t) <= 300 and hmac.compare_digest(
            # Supply sign(t, raw) as part of the expression above.
            sign(t, raw), parts["v1"]
        # Close the multiline expression begun above.
        )
    # Handle (KeyError, ValueError, TypeError) errors without proceeding as if the operation succeeded.
    except (KeyError, ValueError, TypeError):
        # Set valid to False.
        valid = False
    # Require valid; otherwise return the specified validation/conflict error.
    check(valid, "Invalid signature or timestamp", 401)
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Set the order row or order response to get(q, e.data.order_id).
        o = get(q, e.data.order_id)
        # Require not o['paid'] and o['status'] == 'PLACED' and (not q('SELECT 1 FROM payments WHERE id=?', e.id).fetchone()); otherwise return the specified validation/conflict error.
        check(
            # Supply not o['paid'] as part of the expression above.
            not o["paid"]
            # Supply o['status'] == 'PLACED' as part of the expression above.
            and o["status"] == "PLACED"
            # Supply not q('SELECT 1 FROM payments WHERE id=?', e.id).fetchone() as part of the expression above.
            and not q("SELECT 1 FROM payments WHERE id=?", e.id).fetchone(),
            # Supply 'Duplicate or closed payment' as part of the expression above.
            "Duplicate or closed payment",
        # Close the multiline expression begun above.
        )
        # Require o['total'] == e.data.amount; otherwise return the specified validation/conflict error.
        check(o["total"] == e.data.amount, "Incorrect amount", 422)
        # Insert one parameterized row into payments within this transaction.
        q("INSERT INTO payments VALUES(?,?)", e.id, o["id"])
        # Update orders: set paid=1,updated=? for matching rows.
        q("UPDATE orders SET paid=1,updated=? WHERE id=?", time.time(), o["id"])
        # Persist 'PAID' in the order’s audit trail before committing.
        log_event(q, o["id"], "PAID")
        # Return public(get(q, o['id'])) to the caller.
        return public(get(q, o["id"]))


# Register this callable: app.post("/api/payments/webhook").
@app.post("/api/payments/webhook")
# Read raw HTTP bytes and delegate payment verification off the event loop.
async def webhook(req: Request, event: Event, x_signature: str = Header()):
    # Return await asyncio.to_thread(process, event, await req.body(), x_signature) to the caller.
    return await asyncio.to_thread(process, event, await req.body(), x_signature)


# Register this callable: app.post("/api/demo/pay/{id}").
@app.post("/api/demo/pay/{id}")
# Make a synthetic signed payment in evaluation mode only.
def demo(id: str, u: User):
    # Require evaluation; otherwise return the specified validation/conflict error.
    check(evaluation, "Disabled", 404)
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Set the order row or order response to get(q, id).
        o = get(q, id)
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "customer", o["customer"])
    # Set e to Event(id=uid(), type='payment.succeeded', data=Data(order_id=id, amount=o['total'])).
    e = Event(
        # Supply data=Data(order_id=id, amount=o['total']) as part of the expression above.
        id=uid(), type="payment.succeeded", data=Data(order_id=id, amount=o["total"])
    # Close the multiline expression begun above.
    )
    # Set the exact webhook request bytes to e.model_dump_json().encode().
    raw = e.model_dump_json().encode()
    # Set t to int(time.time()).
    t = int(time.time())
    # Return process(e, raw, f't={t},v1={sign(t, raw)}') to the caller.
    return process(e, raw, f"t={t},v1={sign(t,raw)}")


# Register this callable: app.post("/api/riders/{id}/location").
@app.post("/api/riders/{id}/location")
# Store fresh coordinates and record changed route estimates.
def ping(id: str, p: Point, u: User):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "rider", id)
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Require q("UPDATE actors SET lat=?,lng=?,seen=? WHERE id=? AND role='rider'", p.lat, p.lng, time.time(), id).rowcount; otherwise return the specified validation/conflict error.
        check(
            # Supply q as part of the expression above.
            q(
                # Supply "UPDATE actors SET lat=?,lng=?,seen=? WHERE id=? AND role='rider'" as part of the expression above.
                "UPDATE actors SET lat=?,lng=?,seen=? WHERE id=? AND role='rider'",
                # Supply p.lat as part of the expression above.
                p.lat,
                # Supply p.lng as part of the expression above.
                p.lng,
                # Supply time.time() as part of the expression above.
                time.time(),
                # Supply id as part of the expression above.
                id,
            # Continue: Require q("UPDATE actors SET lat=?,lng=?,seen=? WHERE id=? AND role='rider'", p.lat, p.lng, time.time(), id).rowcount; otherwise return the specified validation/conflict error.
            ).rowcount,
            # Supply 'Unknown rider' as part of the expression above.
            "Unknown rider",
            # Supply 404 as part of the expression above.
            404,
        # Close the multiline expression begun above.
        )
        # Recompute and record route ETAs affected by this rider.
        record_route(q, id)
    # Return {'online': True} to the caller.
    return {"online": True}


# Register this callable: app.get("/api/riders/{id}/offers").
@app.get("/api/riders/{id}/offers")
# List current unexpired offers addressed to the authenticated rider.
def inbox(id: str, u: User):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "rider", id)
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Return {'offers': q("SELECT offer_id,order_id FROM offers WHERE rider=? AND state='OPEN' AND deadline>?", id, time.time()).fetchall()} to the caller.
        return {
            # Supply 'offers' as part of the expression above.
            "offers": q(
                # Supply "SELECT offer_id,order_id FROM offers WHERE rider=? AND state='OPEN' AND deadline>?" as part of the expression above.
                "SELECT offer_id,order_id FROM offers WHERE rider=? AND state='OPEN' AND deadline>?",
                # Supply id as part of the expression above.
                id,
                # Supply time.time() as part of the expression above.
                time.time(),
            # Continue: Return {'offers': q("SELECT offer_id,order_id FROM offers WHERE rider=? AND state='OPEN' AND deadline>?", id, time.time()).fetchall()} to the caller.
            ).fetchall()
        # Close the multiline expression begun above.
        }


# Register this callable: app.post("/api/riders/{id}/offers/{offerId}/accept").
@app.post("/api/riders/{id}/offers/{offerId}/accept")
# Atomically convert a valid reservation into one rider assignment.
def accept(id: str, offerId: str, u: User):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "rider", id)
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Set the current wall-clock timestamp to time.time().
        now = time.time()
        # Read * from actors with the supplied filters, without changing data. Consume the first result. Store the result in a.
        a = q("SELECT * FROM actors WHERE id=?", id).fetchone()
        # Read * from offers with the supplied filters, without changing data. Consume the first result. Store the result in offer.
        offer = q(
            # Supply "SELECT * FROM offers WHERE offer_id=? AND rider=? AND state='OPEN' AND deadline>?" as part of the expression above.
            "SELECT * FROM offers WHERE offer_id=? AND rider=? AND state='OPEN' AND deadline>?",
            # Supply offerId as part of the expression above.
            offerId,
            # Supply id as part of the expression above.
            id,
            # Supply now as part of the expression above.
            now,
        # Continue: Read * from offers with the supplied filters, without changing data. Consume the first result. Store the result in offer.
        ).fetchone()
        # Require offer; otherwise return the specified validation/conflict error.
        check(offer, "Expired or unavailable offer")
        # Require a['seen'] > now - 60 and load(q, id, now) <= a['capacity']; otherwise return the specified validation/conflict error.
        check(
            # Supply a['seen'] > now - 60 and load(q, id, now) <= a['capacity'] as part of the expression above.
            a["seen"] > now - 60 and load(q, id, now) <= a["capacity"],
            # Supply 'Offline or full' as part of the expression above.
            "Offline or full",
        # Close the multiline expression begun above.
        )
        # Set the current order identifier to offer['order_id'].
        oid = offer["order_id"]
        # Require q("UPDATE orders SET rider=?,updated=? WHERE id=? AND status='READY' AND rider IS NULL", id, now, oid).rowcount; otherwise return the specified validation/conflict error.
        check(
            # Supply q as part of the expression above.
            q(
                # Supply "UPDATE orders SET rider=?,updated=? WHERE id=? AND status='READY' AND rider IS NULL" as part of the expression above.
                "UPDATE orders SET rider=?,updated=? WHERE id=? AND status='READY' AND rider IS NULL",
                # Supply id as part of the expression above.
                id,
                # Supply now as part of the expression above.
                now,
                # Supply oid as part of the expression above.
                oid,
            # Continue: Require q("UPDATE orders SET rider=?,updated=? WHERE id=? AND status='READY' AND rider IS NULL", id, now, oid).rowcount; otherwise return the specified validation/conflict error.
            ).rowcount,
            # Supply 'Already assigned' as part of the expression above.
            "Already assigned",
        # Close the multiline expression begun above.
        )
        # Update offers: set state='WON' for matching rows.
        q("UPDATE offers SET state='WON' WHERE offer_id=?", offerId)
        # Remove matching jobs rows; the WHERE clause limits the change.
        q("DELETE FROM jobs WHERE order_id=?", oid)
        # Persist 'ASSIGNED' in the order’s audit trail before committing.
        log_event(q, oid, "ASSIGNED", rider=id[:8], offer=offerId[:8])
        # Recompute and record route ETAs affected by this rider.
        record_route(q, id)
        # Return public(get(q, oid)) to the caller.
        return public(get(q, oid))


# Register this callable: app.get("/api/riders/{id}/route").
@app.get("/api/riders/{id}/route")
# Return ordered pickup and drop stops for this rider.
def itinerary(id: str, u: User):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "rider", id)
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Return {'stops': trip(q, id)} to the caller.
        return {"stops": trip(q, id)}


# Read order, location and ETA consistently for the authenticated participant.
def snapshot(id, u):
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Set the order row or order response to get(q, id).
        o = get(q, id)
        # Require u['role'] == 'admin' or u['sub'] in (o['customer'], o['restaurant'], o['rider']); otherwise return the specified validation/conflict error.
        check(
            # Supply u['role'] == 'admin' as part of the expression above.
            u["role"] == "admin"
            # Supply u['sub'] in (o['customer'], o['restaurant'], o['rider']) as part of the expression above.
            or u["sub"] in (o["customer"], o["restaurant"], o["rider"]),
            # Supply 'Forbidden' as part of the expression above.
            "Forbidden",
            # Supply 403 as part of the expression above.
            403,
        # Close the multiline expression begun above.
        )
        # Read lat,lng from actors with the supplied filters, without changing data. Consume the first result. Store the result in shop.
        shop = q("SELECT lat,lng FROM actors WHERE id=?", o["restaurant"]).fetchone()
        # Read * from actors with the supplied filters, without changing data. Consume the first result. Store the result in a.
        a = q("SELECT * FROM actors WHERE id=?", o["rider"]).fetchone()
        # Set the ordered pickup/drop route to trip(q, o['rider']) if a and o['status'] in ('READY', 'PICKED_UP') else [].
        stops = (
            # Supply trip(q, o['rider']) if a and o['status'] in ('READY', 'PICKED_UP') else [] as part of the expression above.
            trip(q, o["rider"]) if a and o["status"] in ("READY", "PICKED_UP") else []
        # Close the multiline expression begun above.
        )
    # Set the response object to dict(public(o), location=None, eta_minutes=None, updated=o['updated'], pickup=shop, delivery={'lat': o['lat'], 'lng': o['lng']}).
    out = dict(
        # Supply public(o) as part of the expression above.
        public(o),
        # Supply location=None as part of the expression above.
        location=None,
        # Supply eta_minutes=None as part of the expression above.
        eta_minutes=None,
        # Supply updated=o['updated'] as part of the expression above.
        updated=o["updated"],
        # Supply pickup=shop as part of the expression above.
        pickup=shop,
        # Supply delivery={'lat': o['lat'], 'lng': o['lng']} as part of the expression above.
        delivery={"lat": o["lat"], "lng": o["lng"]},
    # Close the multiline expression begun above.
    )
    # Enter this branch only if o['status'] == 'DELIVERED' is true.
    if o["status"] == "DELIVERED":
        # Set out['eta_minutes'] to 0.
        out["eta_minutes"] = 0
    # Handle the alternative branch when the earlier condition did not hold.
    elif a and a["seen"] > time.time() - 60:
        # Set out['location'] to {k: a[k] for k in ('lat', 'lng', 'seen')}.
        out["location"] = {k: a[k] for k in ("lat", "lng", "seen")}
        # Set (x, y) to (a['lat'], a['lng']).
        x, y = a["lat"], a["lng"]
        # Set out['eta_minutes'] to estimate(stops, x, y, id).
        out["eta_minutes"] = estimate(stops, x, y, id)
    # Return the response object to the caller.
    return out


# Register this callable: app.get("/api/orders/{id}").
@app.get("/api/orders/{id}")
# Define read with the parameters used below.
def read(id: str, u: User):
    # Return snapshot(id, u) to the caller.
    return snapshot(id, u)


# Yield changed snapshots and occasional keepalive snapshots until a terminal status.
async def events(id, u, o):
    # Set last to None.
    last = None
    # Set sent to 0.
    sent = 0
    # Repeat while time.time() < u['exp'] remains true.
    while time.time() < u["exp"]:
        # Enter this branch only if o != last or time.time() - sent >= 12 is true.
        if o != last or time.time() - sent >= 12:
            # Execute (yield ('data: ' + json.dumps(o) + '\n\n')).
            yield "data: " + json.dumps(o) + "\n\n"
            # Set last to o.
            last = o
            # Set sent to time.time().
            sent = time.time()
        # Enter this branch only if o['status'] in ('DELIVERED', 'CANCELLED') is true.
        if o["status"] in ("DELIVERED", "CANCELLED"):
            # Return without a result to the caller.
            return
        # Execute await asyncio.sleep(0.5).
        await asyncio.sleep(0.5)
        # Set the order row or order response to await asyncio.to_thread(snapshot, id, u).
        o = await asyncio.to_thread(snapshot, id, u)


# Register this callable: app.get(.
@app.get(
    # Continue the surrounding declaration.
    "/api/orders/{id}/track",
    # Continue the surrounding declaration.
    response_class=StreamingResponse,
    # Continue the surrounding declaration.
    responses={200: {"content": {"text/event-stream": {}}}},
# Close the multiline expression begun above.
)
# Open an authenticated server-sent event stream for customer tracking.
def track(id: str, u: User):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "customer")
    # Return StreamingResponse(events(id, u, snapshot(id, u)), media_type='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buf… to the caller.
    return StreamingResponse(
        # Supply events(id, u, snapshot(id, u)) as part of the expression above.
        events(id, u, snapshot(id, u)),
        # Supply media_type='text/event-stream' as part of the expression above.
        media_type="text/event-stream",
        # Supply headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'} as part of the expression above.
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    # Close the multiline expression begun above.
    )


# Validate the support question and target order ID.
class Ask(BaseModel):
    # Declare the expected type for order_id.
    order_id: str
    # Validate question using min_length=1, max_length=500.
    question: str = Field(min_length=1, max_length=500)


# Register this callable: app.post("/api/support/ask").
@app.post("/api/support/ask")
# Resolve a support intent against the authorized order snapshot.
def ask(b: Ask, u: User):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "customer")
    # Return respond(b.question, lambda: snapshot(b.order_id, u)) to the caller.
    return respond(b.question, lambda: snapshot(b.order_id, u))


# Register this callable: app.get("/api/admin/delays").
@app.get("/api/admin/delays")
# Summarize active orders for an administrator.
def delays(u: User):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "admin")
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Read id from orders with the supplied filters, without changing data. Consume all result rows. Store the result in ids.
        ids = q(
            # Supply "SELECT id FROM orders WHERE status NOT IN ('DELIVERED','CANCELLED') ORDER BY updated LIMIT 100" as part of the expression above.
            "SELECT id FROM orders WHERE status NOT IN ('DELIVERED','CANCELLED') ORDER BY updated LIMIT 100"
        # Continue: Read id from orders with the supplied filters, without changing data. Consume all result rows. Store the result in ids.
        ).fetchall()
    # Return [respond('why late', lambda: snapshot(i['id'], u)) for i in ids] to the caller.
    return [respond("why late", lambda: snapshot(i["id"], u)) for i in ids]


# Register this callable: app.post("/api/riders/{id}/offers/{offerId}/decline").
@app.post("/api/riders/{id}/offers/{offerId}/decline")
# Release an unaccepted offer and wake the dispatch queue.
def decline(id: str, offerId: str, u: User):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "rider", id)
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Set the current wall-clock timestamp to time.time().
        now = time.time()
        # Read * from offers with the supplied filters, without changing data. Consume the first result. Store the result in offer.
        offer = q("SELECT * FROM offers WHERE offer_id=? AND rider=? AND state='OPEN' AND deadline>?", offerId, id, now).fetchone()
        # Require offer; otherwise return the specified validation/conflict error.
        check(offer, "Expired or unavailable offer")
        # Atomically free this reservation and schedule the order for a new dispatch attempt.
        release(q, offer, "DECLINED", now)
    # Return {'queued': True} to the caller.
    return {"queued": True}


# Register this callable: app.post("/api/riders/{id}/offline").
@app.post("/api/riders/{id}/offline")
# Mark a rider offline and release their unaccepted offers.
def sign_off(id: str, u: User):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "rider", id)
    # Open tx() and clean it up on exit.
    with tx() as q:
        # Require q("SELECT 1 FROM actors WHERE id=? AND role='rider'", id).fetchone(); otherwise return the specified validation/conflict error.
        check(q("SELECT 1 FROM actors WHERE id=? AND role='rider'", id).fetchone(), "Unknown rider", 404)
        # Set count to offline(q, id, time.time()).
        count = offline(q, id, time.time())
    # Return {'online': False, 'released_offers': count} to the caller.
    return {"online": False, "released_offers": count}


# Register this callable: app.get("/api/orders/{id}/replay").
@app.get("/api/orders/{id}/replay")
# Return cursor-paginated immutable dispatch evidence to the owning restaurant or admin.
def replay(id: str, u: User, after: int = 0):
    # Require after >= 0; otherwise return the specified validation/conflict error.
    check(after >= 0, "Invalid cursor", 422)
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Set order to get(q, id).
        order = get(q, id)
        # Check actor role and ownership before changing or disclosing this resource.
        allow(u, "restaurant", order["restaurant"])
        # Return {'order_id': id, **read_history(q, id, after)} to the caller.
        return {"order_id": id, **read_history(q, id, after)}


# Register this callable: app.get("/api/admin/metrics").
@app.get("/api/admin/metrics")
# Read aggregate operational counters for an administrator.
def admin_metrics(u: User):
    # Check actor role and ownership before changing or disclosing this resource.
    allow(u, "admin")
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Return summary(q) to the caller.
        return summary(q)


# Register this callable: app.get("/api/demo/metrics").
@app.get("/api/demo/metrics")
# Expose only aggregate counters while evaluation mode is enabled.
def demo_metrics():
    # Require evaluation; otherwise return the specified validation/conflict error.
    check(evaluation, "Disabled", 404)
    # Open tx(False) and clean it up on exit.
    with tx(False) as q:
        # Return summary(q) to the caller.
        return summary(q)


# Register this callable: app.get("/api/demo/recovery").
@app.get("/api/demo/recovery")
# Execute the isolated evaluation recovery scenario.
def recovery():
    # Require evaluation; otherwise return the specified validation/conflict error.
    check(evaluation, "Disabled", 404)
    # Import scenario from lab for use by this module.
    from lab import scenario
    # Return scenario() to the caller.
    return scenario()
