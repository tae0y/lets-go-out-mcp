"""End-to-end tests for MCP streamable-http transport.

Tests the full MCP session lifecycle (initialize → initialized → tools/call)
against a live server. Requires the server to be running at the target URL.

Usage:
    # Against local server
    uv run pytest tests/test_e2e_streamable_http.py -v

    # Against remote server
    MCP_SERVER_URL=https://lets-go-out-mcp.example.com/mcp uv run pytest tests/test_e2e_streamable_http.py -v
"""

import json
import os

import httpx
import pytest

MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://localhost:8000/mcp")

TOOL_ARGS = {
    "get_driving_route": {
        "start_name": "서울역",
        "start_lon": 126.9726,
        "start_lat": 37.5546,
        "end_name": "강남역",
        "end_lon": 127.0276,
        "end_lat": 37.4979,
    },
    "get_transit_route": {
        "start_name": "서울역",
        "start_lon": 126.9726,
        "start_lat": 37.5546,
        "end_name": "강남역",
        "end_lon": 127.0276,
        "end_lat": 37.4979,
    },
    "get_pedestrian_route": {
        "start_name": "서울역",
        "start_lon": 126.9726,
        "start_lat": 37.5546,
        "end_name": "강남역",
        "end_lon": 127.0276,
        "end_lat": 37.4979,
    },
}


class MCPSession:
    """Minimal MCP streamable-http client for testing."""

    def __init__(self, url: str, accept: str = "application/json, text/event-stream"):
        self.url = url
        self.accept = accept
        self.session_id = None
        self.client = httpx.Client(timeout=15)
        self._next_id = 1

    def _headers(self):
        h = {
            "Content-Type": "application/json",
            "Accept": self.accept,
        }
        if self.session_id:
            h["mcp-session-id"] = self.session_id
        return h

    def _next_request_id(self):
        rid = self._next_id
        self._next_id += 1
        return rid

    @staticmethod
    def _parse_sse_response(text: str):
        """Extract JSON-RPC result from SSE event stream."""
        for line in text.strip().splitlines():
            if line.startswith("data: "):
                return json.loads(line[6:])
        return json.loads(text)

    def initialize(self):
        resp = self.client.post(
            self.url,
            headers=self._headers(),
            json={
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "e2e-test", "version": "1.0"},
                },
            },
        )
        assert resp.status_code == 200, f"initialize failed: {resp.status_code} {resp.text}"
        self.session_id = resp.headers.get("mcp-session-id")
        assert self.session_id, "No mcp-session-id in response"
        return self._parse_sse_response(resp.text)

    def send_initialized(self):
        resp = self.client.post(
            self.url,
            headers=self._headers(),
            json={
                "jsonrpc": "2.0",
                "method": "notifications/initialized",
            },
        )
        assert resp.status_code == 202, f"initialized notification failed: {resp.status_code}"

    def call_tool(self, name: str, arguments: dict):
        resp = self.client.post(
            self.url,
            headers=self._headers(),
            json={
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            },
        )
        assert resp.status_code == 200, f"tools/call {name} failed: {resp.status_code} {resp.text}"
        return self._parse_sse_response(resp.text)

    def close(self):
        if self.session_id:
            self.client.delete(self.url, headers=self._headers())
        self.client.close()


@pytest.fixture
def mcp_session():
    """Create an initialized MCP session."""
    session = MCPSession(MCP_SERVER_URL)
    session.initialize()
    session.send_initialized()
    yield session
    session.close()


@pytest.fixture
def mcp_session_wildcard_accept():
    """Create an MCP session using Accept: */* (simulates Claude.ai behavior)."""
    session = MCPSession(MCP_SERVER_URL, accept="*/*")
    session.initialize()
    session.send_initialized()
    yield session
    session.close()


def _is_server_running():
    try:
        httpx.get(MCP_SERVER_URL.replace("/mcp", "/"), timeout=3)
        return True
    except Exception:
        return False


requires_server = pytest.mark.skipif(
    not _is_server_running(),
    reason=f"MCP server not running at {MCP_SERVER_URL}",
)


@requires_server
class TestMCPSessionLifecycle:
    def test_initialize(self):
        session = MCPSession(MCP_SERVER_URL)
        result = session.initialize()
        assert result["result"]["serverInfo"]["name"] == "Let's Go Out"
        assert result["result"]["protocolVersion"] == "2024-11-05"
        session.close()

    def test_initialize_wildcard_accept(self):
        """Claude.ai sends Accept: */* — verify the middleware rewrites it."""
        session = MCPSession(MCP_SERVER_URL, accept="*/*")
        result = session.initialize()
        assert result["result"]["serverInfo"]["name"] == "Let's Go Out"
        session.close()
