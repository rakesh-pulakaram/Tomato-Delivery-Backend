# Document this module or function without affecting the business logic.
"""Bound request bursts per signed identity on a single demo instance."""

# Import deque, OrderedDict from collections for use by this module.
from collections import deque, OrderedDict
# Load threading, time for the operations in this module.
import threading, time

# Set buckets to OrderedDict().
buckets = OrderedDict()
# Set lock to threading.Lock().
lock = threading.Lock()


# Maintain a rolling one-minute request window for each identity.
def permitted(subject):
    # Open lock and clean it up on exit.
    with lock:
        # Set the current wall-clock timestamp to time.monotonic().
        now = time.monotonic()
        # Set times to buckets.setdefault(subject, deque()).
        times = buckets.setdefault(subject, deque())
        # Execute buckets.move_to_end(subject).
        buckets.move_to_end(subject)
        # Enter this branch only if len(buckets) > 10000 is true.
        if len(buckets) > 10000:
            # Execute buckets.popitem(last=False).
            buckets.popitem(last=False)
        # Repeat while times and times[0] <= now - 60 remains true.
        while times and times[0] <= now - 60:
            # Execute times.popleft().
            times.popleft()
        # Enter this branch only if len(times) >= 3000 is true.
        if len(times) >= 3000:
            # Return False to the caller.
            return False
        # Execute times.append(now).
        times.append(now)
        # Return True to the caller.
        return True
