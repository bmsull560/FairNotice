"""Runtime configuration for the FairNotice API."""

import os

# Comma-separated list of valid API keys. In production these would come from
# a secrets manager or database.
API_KEYS = set(
    filter(
        None,
        os.environ.get("FAIRNOTICE_API_KEYS", "dev-key-1,dev-key-2").split(","),
    )
)

# Rate-limiting: maximum requests per window, per API key.
RATE_LIMIT_REQUESTS = int(os.environ.get("FAIRNOTICE_RATE_LIMIT_REQUESTS", "100"))
RATE_LIMIT_WINDOW_SECONDS = int(
    os.environ.get("FAIRNOTICE_RATE_LIMIT_WINDOW_SECONDS", "60")
)
