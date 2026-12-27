"""Unified HTTP API Gateway & Static SPA server for Evento."""

from gateway.server import (
    FRONTEND_DIR,
    PROJECT_ROOT,
    UserAccountsAppContext,
    create_request_handler,
    handle_api_request,
    is_dev_outbox_enabled,
    run_server,
)

__all__ = [
    "FRONTEND_DIR",
    "PROJECT_ROOT",
    "UserAccountsAppContext",
    "create_request_handler",
    "handle_api_request",
    "is_dev_outbox_enabled",
    "run_server",
]
