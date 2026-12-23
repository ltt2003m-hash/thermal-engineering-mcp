"""MAZELU Heat Exchange Thermal Engineering MCP Server package."""

from .server import (
    PROTOCOL_VERSION,
    SERVER_NAME,
    SERVER_VERSION,
    TOOLS_SCHEMA,
    handle_jsonrpc_request,
    main,
    serve_stdio,
)

__version__ = SERVER_VERSION

__all__ = [
    "__version__",
    "PROTOCOL_VERSION",
    "SERVER_NAME",
    "SERVER_VERSION",
    "TOOLS_SCHEMA",
    "handle_jsonrpc_request",
    "main",
    "serve_stdio",
]
