"""Optional zero-dependency Streamable HTTP transport for MAZELU Heat Exchange Thermal Engineering MCP Server.

Exposes:
  - GET/HEAD /health, /, /mcp, /.well-known/mcp.json -> HTTP 200 JSON readiness & tool catalog (Glama & MCP probe compatible)
  - POST     /mcp                                    -> JSON-RPC 2.0 MCP endpoint (initialize, ping, tools/list, tools/call)

Usage:
  python streamable_http.py --host 127.0.0.1 --port 8765
  python server.py --http --host 127.0.0.1 --port 8765
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Union

from .server import (
    BRAND_EN,
    CONTACT_EMAIL,
    CONTACT_PHONE,
    OFFICIAL_PORTAL_ROOT,
    PROTOCOL_VERSION,
    SERVER_NAME,
    SERVER_VERSION,
    TOOLS_SCHEMA,
    handle_jsonrpc_request,
)

_READY_PATHS = {"/", "/health", "/mcp", "/mcp/", "/.well-known/mcp.json"}


class ThermalMcpHttpHandler(BaseHTTPRequestHandler):
    """基于 Python stdlib ThreadingHTTPServer 的轻量级 Streamable HTTP MCP 处理器（兼容 Glama/Smithery GET & HEAD 探活）。"""

    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept, Authorization, Mcp-Session-Id, Mcp-Protocol-Version")
        self.send_header("Mcp-Protocol-Version", PROTOCOL_VERSION)

    def _health_payload(self) -> Dict[str, Any]:
        return {
            "status": "ok",
            "server": SERVER_NAME,
            "version": SERVER_VERSION,
            "protocol_version": PROTOCOL_VERSION,
            "transport": "streamable-http",
            "brand": BRAND_EN,
            "official_site": OFFICIAL_PORTAL_ROOT,
            "contact_email": CONTACT_EMAIL,
            "contact_phone": CONTACT_PHONE,
            "tools": [t["name"] for t in TOOLS_SCHEMA],
        }

    def _send_json(self, status_code: int, payload: Any, head_only: bool = False) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors_headers()
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def _send_empty(self, status_code: int) -> None:
        self.send_response(status_code)
        self.send_header("Content-Length", "0")
        self._send_cors_headers()
        self.end_headers()

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send_empty(204)

    def do_HEAD(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path in _READY_PATHS:
            self._send_json(200, self._health_payload(), head_only=True)
            return
        self._send_json(404, {"error": "Not found", "supported_endpoints": ["GET /health", "GET /mcp", "POST /mcp"]}, head_only=True)

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path in _READY_PATHS:
            self._send_json(200, self._health_payload())
            return
        self._send_json(404, {"error": "Not found", "supported_endpoints": ["GET /health", "GET /mcp", "POST /mcp"]})

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        if path not in ("/mcp", "/"):
            self._send_json(404, {"error": "Not found", "supported_endpoints": ["GET /health", "POST /mcp"]})
            return

        length_hdr = self.headers.get("Content-Length", "0")
        try:
            content_length = int(length_hdr)
        except ValueError:
            self._send_json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid Content-Length"}})
            return

        raw_bytes = self.rfile.read(max(0, content_length))
        try:
            msg: Union[Dict[str, Any], List[Dict[str, Any]]] = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self._send_json(
                400,
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}},
            )
            return

        if isinstance(msg, list):
            responses = []
            for item in msg:
                if isinstance(item, dict):
                    resp = handle_jsonrpc_request(item)
                    if resp is not None:
                        responses.append(resp)
            if not responses:
                self._send_empty(202)
            else:
                self._send_json(200, responses)
            return

        if not isinstance(msg, dict):
            self._send_json(
                400,
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}},
            )
            return

        resp: Optional[Dict[str, Any]] = handle_jsonrpc_request(msg)
        if resp is None:
            self._send_empty(202)
            return
        self._send_json(200, resp)


def create_http_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    """创建已绑定地址与端口的 ThreadingHTTPServer 实例。"""
    return ThreadingHTTPServer((host, port), ThermalMcpHttpHandler)


def serve_http(host: str = "127.0.0.1", port: int = 8765) -> None:
    """启动本地 Streamable HTTP MCP 服务直到收到中断信号。"""
    httpd = create_http_server(host, port)
    try:
        httpd.serve_forever()
    finally:
        httpd.server_close()


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="MAZELU Heat Exchange Streamable HTTP MCP Server")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default 8765)")
    args = parser.parse_args(argv)
    serve_http(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
