"""
Backwards-compatible entry point for the unified Evento API Gateway.

The Gateway implementation now lives in `gateway/server.py` and the SPA assets
live in `frontend/` at the project root. This thin shim preserves full compatibility
for existing imports, tests, and `python modules/user_accounts/web_server.py`.
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from gateway.server import *  # noqa: F401,F403
from gateway.server import run_server

if __name__ == "__main__":
    host = os.environ.get("EVENTO_HOST", "127.0.0.1")
    port = int(os.environ.get("EVENTO_PORT", "8000"))
    run_server(host=host, port=port)
