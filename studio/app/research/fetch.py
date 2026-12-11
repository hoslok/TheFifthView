"""SSRF-hardened local HTTP fetcher for source documents (HTML & PDF)."""

import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx


MAX_BYTES = 10 * 1024 * 1024  # 10 MB cap
TIMEOUT_SECONDS = 15.0


class UnsafeURLError(ValueError):
    """Raised when a URL targets a forbidden scheme, host, or private IP."""


@dataclass
class FetchResponse:
    url: str
    final_url: str
    status_code: int
    content_type: str
    body: bytes
    retrieval_status: str  # full_document, access_denied, paywalled, source_unavailable


def validate_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme.lower() not in ("http", "https"):
        raise UnsafeURLError(f"Unsupported URL scheme: {parsed.scheme}")
    host = parsed.hostname
    if not host:
        raise UnsafeURLError("Missing hostname")
    if host.lower() in ("localhost", "localhost.localdomain"):
        raise UnsafeURLError("Loopback hostname forbidden")

    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise UnsafeURLError(f"DNS resolution failed for {host}: {exc}") from exc

    for info in infos:
        ip_str = info[4][0]
        ip = ipaddress.ip_address(ip_str)
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        ):
            raise UnsafeURLError(f"Blocked non-public IP {ip_str} for host {host}")


async def safe_fetch(url: str) -> FetchResponse:
    validate_public_url(url)

    headers = {
        "User-Agent": "TheFifthViewResearchBot/1.0 (+https://thefifthview.in)",
        "Accept": "text/html,application/pdf,application/xhtml+xml;q=0.9,*/*;q=0.8",
    }

    async with httpx.AsyncClient(
        timeout=TIMEOUT_SECONDS,
        follow_redirects=True,
        max_redirects=5,
        headers=headers,
    ) as client:
        resp = await client.get(url)
        final_url = str(resp.url)
        if final_url != url:
            validate_public_url(final_url)

        if resp.status_code in (401, 403):
            return FetchResponse(url, final_url, resp.status_code, "", b"", "access_denied")
        if resp.status_code == 402:
            return FetchResponse(url, final_url, resp.status_code, "", b"", "paywalled")
        if resp.status_code >= 400:
            return FetchResponse(url, final_url, resp.status_code, "", b"", "source_unavailable")

        raw = resp.content[:MAX_BYTES]
        ctype = resp.headers.get("content-type", "").lower()
        return FetchResponse(url, final_url, resp.status_code, ctype, raw, "full_document")
