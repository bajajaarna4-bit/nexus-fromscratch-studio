"""SSRF-guarded outbound HTTP GET tool."""

from __future__ import annotations
import ipaddress
import socket
from typing import Any
from urllib.parse import urlparse
import httpx
from backend.app.tools.base import BaseTool, ToolPermissionScope


PRIVATE_IP_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]

BLOCKED_HOSTNAMES = {
    "localhost", "127.0.0.1", "0.0.0.0", "metadata.google.internal",
    "instance-data", "169.254.169.254"
}


def is_ssrf_safe_url(target_url: str) -> tuple[bool, str]:
    """Validate that URL does not resolve to private/internal networks or metadata endpoints."""
    try:
        parsed = urlparse(target_url)
        if parsed.scheme not in ("http", "https"):
            return False, f"Prohibited URL scheme '{parsed.scheme}'. Only http and https are allowed."

        hostname = parsed.hostname
        if not hostname:
            return False, "Missing hostname in URL."

        if hostname.lower() in BLOCKED_HOSTNAMES:
            return False, f"Access to hostname '{hostname}' is blocked by zero-trust SSRF policy."

        # DNS resolution check
        addr_infos = socket.getaddrinfo(hostname, None)
        for family, _, _, _, sockaddr in addr_infos:
            ip_str = sockaddr[0]
            ip_obj = ipaddress.ip_address(ip_str)
            for net in PRIVATE_IP_NETWORKS:
                if ip_obj in net:
                    return False, f"Target IP {ip_str} falls inside internal private network {net}."

        return True, "Safe"
    except Exception as e:
        return False, f"SSRF resolution failed: {str(e)}"


class HttpFetchTool(BaseTool):
    """Secure outbound HTTP fetcher with strict SSRF defense."""

    name = "http_fetch"
    description = (
        "Perform outbound HTTP GET requests to public APIs and web pages. "
        "Strictly enforces SSRF protection, blocking internal IPs, localhost, and cloud metadata."
    )
    scope = ToolPermissionScope.NETWORK_FETCH
    is_sandboxed = True
    timeout_seconds = 10.0

    parameters_schema = {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "Public HTTP/HTTPS URL to fetch."
            },
            "max_bytes": {
                "type": "integer",
                "default": 10000,
                "description": "Maximum bytes to read from response (default 10,000)."
            }
        },
        "required": ["url"]
    }

    async def execute(self, arguments: dict[str, Any]) -> dict[str, Any]:
        url = str(arguments.get("url", "")).strip()
        max_bytes = min(int(arguments.get("max_bytes", 10000)), 50000)

        is_safe, reason = is_ssrf_safe_url(url)
        if not is_safe:
            return {
                "url": url,
                "success": False,
                "error": f"Security Policy Blocked: {reason}"
            }

        async with httpx.AsyncClient(timeout=self.timeout_seconds, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "NEXUS-ReAct-Agent/1.0"})
            text = resp.text[:max_bytes]
            return {
                "url": url,
                "status_code": resp.status_code,
                "content_type": resp.headers.get("content-type", "unknown"),
                "bytes_read": len(text.encode("utf-8")),
                "content": text
            }
