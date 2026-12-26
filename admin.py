# Document this module or function without affecting the business logic.
"""Run on the server with the same private JWT_SECRET as the web app."""

# Load os for the operations in this module.
import os
# Import load_dotenv from dotenv for use by this module.
from dotenv import load_dotenv

# Read local configuration from .env without overriding supplied environment variables.
load_dotenv()
# Enter this branch only if len(os.getenv('JWT_SECRET', '')) < 32 is true.
if len(os.getenv("JWT_SECRET", "")) < 32:
    # Stop this path by raising SystemExit('Set a stable JWT_SECRET with at least 32 characters and restart the server.').
    raise SystemExit(
        # Supply 'Set a stable JWT_SECRET with at least 32 characters and restart the server.' as part of the expression above.
        "Set a stable JWT_SECRET with at least 32 characters and restart the server."
    # Close the multiline expression begun above.
    )
# Import token from main for use by this module.
from main import token

# Report token('operations', 'admin') to the console.
print(token("operations", "admin"))
