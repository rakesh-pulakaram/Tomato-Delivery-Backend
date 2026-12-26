# Document this module or function without affecting the business logic.
"""Local multinomial Naive Bayes intent router. Only tool output supplies facts."""

# Import Counter from collections for use by this module.
from collections import Counter
# Load re, math, time for the operations in this module.
import re, math, time


# Normalize question text into lowercase ASCII words.
def words(text):
    # Return re.findall('[a-z]+', text.lower()) to the caller.
    return re.findall("[a-z]+", text.lower())


# Set examples to {'track': 'where is my order track my food rider location status eta when will it arrive how far delivery update', 'delay': 'why is ….
examples = {
    # Supply 'where is my order track my food rider location status eta when will it arrive how far delivery update' as part of the expression above.
    "track": "where is my order track my food rider location status eta when will it arrive how far delivery update",
    # Supply 'why is my order late why delayed delay waiting long slow taking forever stuck reason overdue' as part of the expression above.
    "delay": "why is my order late why delayed delay waiting long slow taking forever stuck reason overdue",
# Close the multiline expression begun above.
}
# Set the grouped outcome counts to {k: Counter(words(v)) for k, v in examples.items()}.
counts = {k: Counter(words(v)) for k, v in examples.items()}
# Set vocab to set().union(*counts.values()).
vocab = set().union(*counts.values())


# Choose a likely local support intent from known vocabulary.
def classify(question):
    # Set terms to set(words(question)) & vocab - {'my', 'is', 'it', 'order'}.
    terms = set(words(question)) & vocab - {"my", "is", "it", "order"}
    # Enter this branch only if not terms is true.
    if not terms:
        # Return 'unknown' to the caller.
        return "unknown"

    # Compute a smoothed Naive Bayes log likelihood for a candidate intent.
    def score(k):
        # Set c to counts[k].
        c = counts[k]
        # Return sum((math.log((1 + c[t]) / (c.total() + len(vocab))) for t in terms)) to the caller.
        return sum(math.log((1 + c[t]) / (c.total() + len(vocab))) for t in terms)

    # Return max(counts, key=score) to the caller.
    return max(counts, key=score)


# Derive the current order stage using confirmed snapshot properties.
def reason(o):
    # Enter this branch only if o['status'] in ('DELIVERED', 'CANCELLED') is true.
    if o["status"] in ("DELIVERED", "CANCELLED"):
        # Return 'CLOSED' to the caller.
        return "CLOSED"
    # Enter this branch only if not o['paid'] is true.
    if not o["paid"]:
        # Return 'PAYMENT_PENDING' to the caller.
        return "PAYMENT_PENDING"
    # Enter this branch only if o['status'] == 'PLACED' is true.
    if o["status"] == "PLACED":
        # Return 'AWAITING_RESTAURANT' to the caller.
        return "AWAITING_RESTAURANT"
    # Enter this branch only if o['status'] == 'ACCEPTED' is true.
    if o["status"] == "ACCEPTED":
        # Return 'PREPARING' to the caller.
        return "PREPARING"
    # Enter this branch only if not o['rider_id'] is true.
    if not o["rider_id"]:
        # Return 'WAITING_FOR_RIDER' to the caller.
        return "WAITING_FOR_RIDER"
    # Enter this branch only if not o['location'] is true.
    if not o["location"]:
        # Return 'STALE_LOCATION' to the caller.
        return "STALE_LOCATION"
    # Return 'EN_ROUTE' if o['status'] == 'PICKED_UP' else 'AWAITING_PICKUP' to the caller.
    return "EN_ROUTE" if o["status"] == "PICKED_UP" else "AWAITING_PICKUP"


# Build a grounded customer support answer using live order information.
def respond(question, lookup):
    # Set intent to classify(question).
    intent = classify(question)
    # Set the order row or order response to lookup().
    o = lookup()
    # Set tag to reason(o).
    tag = reason(o)
    # Set eta to o['eta_minutes'].
    eta = o["eta_minutes"]
    # Set answer to f"Order {o['status']}. " + (f'ETA {eta} min.' if eta is not None else 'No current ETA.').
    answer = f"Order {o['status']}. " + (
        # Supply f'ETA {eta} min.' if eta is not None else 'No current ETA.' as part of the expression above.
        f"ETA {eta} min." if eta is not None else "No current ETA."
    # Close the multiline expression begun above.
    )
    # Enter this branch only if intent == 'delay' is true.
    if intent == "delay":
        # Update answer using f" Current stage: {tag.lower().replace('_', ' ')}. No confirmed cause of delay.".
        answer += f" Current stage: {tag.lower().replace('_',' ')}. No confirmed cause of delay."
    # Enter this branch only if intent == 'unknown' is true.
    if intent == "unknown":
        # Set answer to 'Ask where your order is or why it is late.'.
        answer = "Ask where your order is or why it is late."
    # Return dict(order_id=o['id'], intent=intent, status=o['status'], delay_reason=tag, seconds_in_stage=max(0, int(time.time() - o['updated']))… to the caller.
    return dict(
        # Supply order_id=o['id'] as part of the expression above.
        order_id=o["id"],
        # Supply intent=intent as part of the expression above.
        intent=intent,
        # Supply status=o['status'] as part of the expression above.
        status=o["status"],
        # Supply delay_reason=tag as part of the expression above.
        delay_reason=tag,
        # Supply seconds_in_stage=max(0, int(time.time() - o['updated'])) as part of the expression above.
        seconds_in_stage=max(0, int(time.time() - o["updated"])),
        # Supply answer=answer as part of the expression above.
        answer=answer,
        # Supply tools=['lookup_order', 'classify_stage'] as part of the expression above.
        tools=["lookup_order", "classify_stage"],
    # Close the multiline expression begun above.
    )
