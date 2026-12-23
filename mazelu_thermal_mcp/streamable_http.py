"""Optional zero-dependency Streamable HTTP transport for MAZELU Heat Exchange Thermal Engineering MCP Server.

Exposes:
  - GET  /health -> HTTP 200 JSON readiness & tool catalog
  - POST /mcp    -> JSON-RPC 2.0 MCP endpoint (initialize, ping, tools/list, tools/call)

Usage:
  python streamable_http.py --host 127.0.0.1 --port 8765
  python server.py --http --host 127.0.0.1 --port 8765
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple, Union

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


class ThermalMcpHttpHandler(BaseHTTPRequestHandler):
    """基于 Python stdlib ThreadingHTTPServer 的轻量级 Streamable HTTP MCP 处理器。"""

    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # 避免单元测试输出刷屏；保持静默日志
        return

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept, Mcp-Session-Id")

    def _send_json(self, status_code: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_empty(self, status_code: int) -> None:
        self.send_response(status_code)
        self.send_header("Content-Length", "0")
        self._send_cors_headers()
        self.end_headers()

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send_empty(204)

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/health":
            self._send_json(
                200,
                {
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
                },
            )
            return
        self._send_json(404, {"error": "Not found", "supported_endpoints": ["GET /health", "POST /mcp"]})

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path != "/mcp":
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
