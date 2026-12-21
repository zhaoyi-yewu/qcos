#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------
# Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
#
# qcos is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions
# of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#         http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
#     WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

"""Proxy local AI model APIs with CORS and private-network access support.

Usage:
    python bin/qcos-ai-proxy.py
    python bin/qcos-ai-proxy.py --target-base http://127.0.0.1:11434
    python bin/qcos-ai-proxy.py --allowed-origin https://qcos.example.com
    python bin/qcos-ai-proxy.py -d

The default upstream is an OpenAI-compatible service on port 15721. Set the
QCOS AI provider base URL to http://127.0.0.1:18721/v1 when using the defaults.
Only Python's standard library is required.
"""

import argparse
import json
import logging
import sys
import time
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

LISTEN_HOST = "127.0.0.1"
LISTEN_PORT = 18721
TARGET_BASE = "http://127.0.0.1:15721"
ALLOWED_ORIGIN = "*"
ALLOWED_HEADERS = (
    "Content-Type, Authorization, X-Requested-With, Anthropic-Version, "
    "x-api-key, OpenAI-Beta"
)
ALLOWED_METHODS = "GET, HEAD, POST, PUT, PATCH, DELETE, OPTIONS"
UPSTREAM_TIMEOUT = 600.0
STREAM_CHUNK_SIZE = 64 * 1024

HOP_BY_HOP_HEADERS = frozenset(
    {
        "connection",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "proxy-connection",
        "te",
        "trailer",
        "transfer-encoding",
        "upgrade",
    }
)
SKIPPED_REQUEST_HEADERS = HOP_BY_HOP_HEADERS | frozenset(
    {
        "access-control-request-headers",
        "access-control-request-method",
        "access-control-request-private-network",
        "content-length",
        "expect",
        "host",
        "origin",
    }
)
SKIPPED_RESPONSE_HEADERS = HOP_BY_HOP_HEADERS | frozenset({"content-length"})
SENSITIVE_HEADERS = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "x-api-key",
        "cookie",
        "set-cookie",
    }
)
DEBUG_BODY_PREVIEW_BYTES = 4096

LOG = logging.getLogger("qcos.ai_proxy")


def _debug_headers(headers):
    """Return headers as a dict with credential values masked."""
    return {
        name: ("***" if name.lower() in SENSITIVE_HEADERS else value)
        for name, value in headers.items()
    }


def _debug_body_preview(body):
    """Return a bounded UTF-8 preview of a request body for debug logs."""
    if not body:
        return "<empty>"
    text = body[:DEBUG_BODY_PREVIEW_BYTES].decode("utf-8", errors="replace")
    if len(body) > DEBUG_BODY_PREVIEW_BYTES:
        text += f"... <{len(body)} bytes total>"
    return text


def _safe_path(raw_path):
    """Return the URL path without query string, tolerating bad input."""
    try:
        return urlsplit(raw_path).path
    except ValueError:
        return "<unparseable path>"


def parse_args():
    """Parse and validate command-line arguments."""
    parser = argparse.ArgumentParser(
        description="CORS/PNA proxy for local OpenAI-compatible AI APIs."
    )
    parser.add_argument("--listen-host", default=LISTEN_HOST)
    parser.add_argument("--listen-port", default=LISTEN_PORT, type=int)
    parser.add_argument("--target-base", default=TARGET_BASE)
    parser.add_argument(
        "--allowed-origin",
        default=ALLOWED_ORIGIN,
        help="Allowed browser origin; use comma-separated origins or '*'.",
    )
    parser.add_argument(
        "--timeout",
        default=UPSTREAM_TIMEOUT,
        type=float,
        help="Upstream connection/read timeout in seconds.",
    )
    parser.add_argument(
        "-d",
        "--debug",
        action="store_true",
        help="Enable debug logging (headers and bounded body previews).",
    )
    args = parser.parse_args()

    if not 1 <= args.listen_port <= 65535:
        parser.error("--listen-port must be between 1 and 65535")
    if args.timeout <= 0:
        parser.error("--timeout must be greater than zero")

    args.target_base = normalize_target_base(args.target_base, parser)
    args.allowed_origins = frozenset(
        origin.strip()
        for origin in args.allowed_origin.split(",")
        if origin.strip()
    )
    if not args.allowed_origins:
        parser.error("--allowed-origin must not be empty")
    return args


def normalize_target_base(value, parser):
    """Validate the upstream URL and remove trailing slashes."""
    target_base = value.strip().rstrip("/")
    try:
        parsed = urlsplit(target_base)
        target_port = parsed.port
    except ValueError as error:
        parser.error(f"invalid --target-base: {error}")
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or not parsed.hostname
    ):
        parser.error("--target-base must be an absolute HTTP(S) URL")
    if target_port == 0:
        parser.error("--target-base port must be between 1 and 65535")
    if parsed.username or parsed.password:
        parser.error("--target-base must not contain credentials")
    if parsed.query or parsed.fragment:
        parser.error("--target-base must not contain a query or fragment")
    return target_base


class CorsPnaProxyHandler(BaseHTTPRequestHandler):
    """Forward requests to one configured upstream AI service."""

    protocol_version = "HTTP/1.1"
    server_version = "QcosAiProxy/1.0"
    sys_version = ""

    def _allowed_origin(self):
        origin = self.headers.get("Origin")
        configured = self.server.allowed_origins
        if "*" in configured:
            return origin or "*"
        if origin is None:
            return None
        return origin if origin in configured else None

    def _origin_is_allowed(self):
        origin = self.headers.get("Origin")
        configured = self.server.allowed_origins
        return origin is None or "*" in configured or origin in configured

    def _set_cors_pna_headers(self):
        allow_origin = self._allowed_origin()
        if allow_origin is not None:
            self.send_header("Access-Control-Allow-Origin", allow_origin)
        self.send_header("Access-Control-Allow-Methods", ALLOWED_METHODS)
        requested_headers = self.headers.get("Access-Control-Request-Headers")
        self.send_header(
            "Access-Control-Allow-Headers",
            requested_headers or ALLOWED_HEADERS,
        )
        self.send_header("Access-Control-Allow-Private-Network", "true")
        if self.headers.get("Origin") and allow_origin != "*":
            self.send_header("Access-Control-Allow-Credentials", "true")
        self.send_header("Vary", "Origin")

    def _send_json(self, status, payload):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._set_cors_pna_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _send_json_safely(self, status, payload):
        """Send a JSON response without raising on a dead client socket."""
        try:
            self._send_json(status, payload)
        except (BrokenPipeError, ConnectionResetError):
            LOG.debug("Client disconnected before JSON response could be sent")
            self.close_connection = True
        except OSError as error:
            LOG.warning("Failed to send JSON response: %s", error)
            self.close_connection = True

    def do_OPTIONS(self):
        """Answer browser CORS and private-network preflight requests."""
        if not self._origin_is_allowed():
            self._send_json_safely(403, {"error": "Origin is not allowed"})
            return
        self.send_response(204)
        self._set_cors_pna_headers()
        self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_request_body(self):
        transfer_encoding = self.headers.get("Transfer-Encoding")
        if transfer_encoding and transfer_encoding.lower() != "identity":
            self._send_json_safely(
                501,
                {"error": "Chunked client requests are not supported"},
            )
            return False, None
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json_safely(400, {"error": "Invalid Content-Length"})
            return False, None
        if content_length < 0:
            self._send_json_safely(400, {"error": "Invalid Content-Length"})
            return False, None
        if not content_length:
            return True, None
        try:
            body = self.rfile.read(content_length)
        except (ConnectionResetError, BrokenPipeError) as error:
            LOG.debug("Client disconnected while sending body: %s", error)
            self.close_connection = True
            return False, None
        except OSError as error:
            LOG.warning("Failed to read request body: %s", error)
            self.close_connection = True
            return False, None
        return True, body

    def _upstream_connection(self):
        connection_class = (
            HTTPSConnection
            if self.server.target_scheme == "https"
            else HTTPConnection
        )
        return connection_class(
            self.server.target_host,
            self.server.target_port,
            timeout=self.server.upstream_timeout,
        )

    def _upstream_path(self):
        return f"{self.server.target_path}/{self.path.lstrip('/')}"

    def _upstream_headers(self):
        return {
            name: value
            for name, value in self.headers.items()
            if name.lower() not in SKIPPED_REQUEST_HEADERS
        }

    def _relay_response(self, response):
        self.send_response(response.status)
        self._set_cors_pna_headers()
        for name, value in response.headers.items():
            lower_name = name.lower()
            if (
                lower_name not in SKIPPED_RESPONSE_HEADERS
                and not lower_name.startswith("access-control-")
            ):
                self.send_header(name, value)

        content_length = response.headers.get("Content-Length")
        if content_length is not None:
            self.send_header("Content-Length", content_length)
        else:
            self.close_connection = True
            self.send_header("Connection", "close")
        self.end_headers()

        if self.command == "HEAD":
            return
        while True:
            chunk = response.read1(STREAM_CHUNK_SIZE)
            if not chunk:
                break
            self.wfile.write(chunk)
            self.wfile.flush()

    def _relay_response_safely(self, response):
        try:
            self._relay_response(response)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except (HTTPException, OSError) as error:
            LOG.warning("Upstream response interrupted: %s", error)
            self.close_connection = True

    def _proxy_request(self):
        """Forward one request, preserving upstream errors and streams."""
        try:
            self._proxy_request_guarded()
        except Exception:
            LOG.exception(
                "Unexpected proxy error for %s %s",
                self.command,
                _safe_path(self.path),
            )
            self._send_json_safely(500, {"error": "Internal proxy error"})

    def _proxy_request_guarded(self):
        if not self._origin_is_allowed():
            self._send_json_safely(403, {"error": "Origin is not allowed"})
            return
        body_valid, body = self._read_request_body()
        if not body_valid:
            return

        upstream_path = self._upstream_path()
        if LOG.isEnabledFor(logging.DEBUG):
            LOG.debug(
                "Request %s %s headers=%s body=%s",
                self.command,
                self.path,
                _debug_headers(self.headers),
                _debug_body_preview(body),
            )
            LOG.debug(
                "Forwarding to %s://%s:%s%s",
                self.server.target_scheme,
                self.server.target_host,
                self.server.target_port,
                upstream_path,
            )

        connection = self._upstream_connection()
        try:
            connection.request(
                self.command,
                upstream_path,
                body=body,
                headers=self._upstream_headers(),
            )
            response = connection.getresponse()
        except (HTTPException, OSError) as error:
            connection.close()
            LOG.error("Upstream request failed: %s", error)
            self._send_json_safely(
                502, {"error": f"Proxy upstream error: {error}"}
            )
            return

        LOG.debug(
            "Upstream response %s headers=%s",
            response.status,
            _debug_headers(response.headers),
        )
        try:
            with response:
                self._relay_response_safely(response)
        finally:
            connection.close()

    def do_GET(self):
        self._proxy_request()

    def do_HEAD(self):
        self._proxy_request()

    def do_POST(self):
        self._proxy_request()

    def do_PUT(self):
        self._proxy_request()

    def do_PATCH(self):
        self._proxy_request()

    def do_DELETE(self):
        self._proxy_request()

    def log_request(self, code="-", size="-"):
        """Log request paths without query strings or credentials."""
        LOG.info("%s %s -> %s", self.command, _safe_path(self.path), code)

    def log_message(self, message_format, *args):
        client = self.client_address[0] if self.client_address else "<unknown>"
        LOG.info("%s - %s", client, message_format % args)


class AiProxyServer(ThreadingHTTPServer):
    """Threaded HTTP server with immutable proxy configuration."""

    daemon_threads = True

    def __init__(
        self,
        server_address,
        target_base,
        allowed_origins,
        upstream_timeout,
    ):
        parsed_target = urlsplit(target_base)
        self.target_scheme = parsed_target.scheme
        self.target_host = parsed_target.hostname
        self.target_port = parsed_target.port
        self.target_path = parsed_target.path
        self.allowed_origins = allowed_origins
        self.upstream_timeout = upstream_timeout
        super().__init__(server_address, CorsPnaProxyHandler)

    def handle_error(self, request, client_address):
        """Keep serving after an unexpected request-handler failure."""
        client = client_address[0] if client_address else "<unknown>"
        LOG.exception("Unhandled request error from %s", client)


def main():
    """Start the proxy until interrupted."""
    args = parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        server = AiProxyServer(
            (args.listen_host, args.listen_port),
            args.target_base,
            args.allowed_origins,
            args.timeout,
        )
    except Exception:
        LOG.critical(
            "Failed to listen on http://%s:%s (target %s)",
            args.listen_host,
            args.listen_port,
            args.target_base,
            exc_info=True,
        )
        sys.exit(1)
    LOG.info(
        "Listening on http://%s:%s -> %s",
        args.listen_host,
        args.listen_port,
        args.target_base,
    )
    if args.debug:
        LOG.debug("Debug logging enabled")
    try:
        while True:
            try:
                server.serve_forever()
            except Exception:
                LOG.exception("AI proxy server error; restarting")
                time.sleep(1.0)
    except KeyboardInterrupt:
        LOG.info("Stopping AI proxy")
    finally:
        server.server_close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception:
        LOG.critical("AI proxy terminated unexpectedly", exc_info=True)
        sys.exit(1)
