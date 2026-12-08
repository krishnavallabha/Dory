"""Fetch a public web page safely.

Every page Dory reads for research goes through safe_get. It refuses anything
that could reach this laptop, the home network or a cloud metadata service:
- only http and https on the normal ports, no user:password@ in the link;
- the host name is looked up first, and every address it gives must be public;
- the request is then sent to that checked address (so a second, different DNS
  answer cannot sneak in), with the real name kept for the Host header and TLS;
- redirects are followed by hand, at most MAX_REDIRECTS, each checked the same way;
- the body is cut off at MAX_BYTES.
"""

import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx

MAX_REDIRECTS = 5
MAX_BYTES = 2_000_000
TIMEOUT = 15
USER_AGENT = "Dory/0.1 (personal research assistant)"


class Blocked(Exception):
    """The link points somewhere Dory must never fetch."""


@dataclass
class Page:
    url: str  # the final address after redirects
    status: int
    content_type: str
    text: str


def check_url(url, resolve=socket.getaddrinfo):
    """Return (url parts, one checked public IP) or raise Blocked."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        raise Blocked("only http and https links")
    if parts.username is not None or parts.password is not None:
        raise Blocked("no user name or password in links")
    host = parts.hostname
    try:
        port = parts.port
    except ValueError:
        raise Blocked("bad port")
    if not host or port not in (None, 80, 443):
        raise Blocked("only normal web ports")
    try:
        answers = resolve(host, port or (443 if parts.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except (OSError, UnicodeError):
        raise Blocked("host not found")
    addresses = {answer[4][0].split("%")[0] for answer in answers}
    if not addresses:
        raise Blocked("host not found")
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        # is_global is False for loopback, private, link-local (metadata), shared and reserved ranges.
        if not ip.is_global or ip.is_multicast:
            raise Blocked("address is not public")
    return parts, sorted(addresses)[0]


def safe_get(url, client=None, resolve=socket.getaddrinfo):
    """GET a public page and return a Page. Raises Blocked or httpx.HTTPError."""
    own_client = client is None
    client = client or httpx.Client(timeout=TIMEOUT)
    try:
        for _ in range(MAX_REDIRECTS + 1):
            parts, ip = check_url(url, resolve)
            pinned_host = f"[{ip}]" if ":" in ip else ip
            netloc = pinned_host if parts.port is None else f"{pinned_host}:{parts.port}"
            pinned = urlunsplit((parts.scheme, netloc, parts.path or "/", parts.query, ""))
            host_header = parts.hostname if parts.port is None else f"{parts.hostname}:{parts.port}"
            request = client.build_request(
                "GET",
                pinned,
                headers={"Host": host_header, "User-Agent": USER_AGENT, "Accept": "text/html,text/plain;q=0.9,*/*;q=0.1"},
                # TLS checks the certificate against the real name, not the IP.
                extensions={"sni_hostname": parts.hostname},
            )
            response = client.send(request, stream=True, follow_redirects=False)
            try:
                if response.is_redirect:
                    location = response.headers.get("location", "")
                    url = urljoin(url, location)
                    continue
                body = bytearray()
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) >= MAX_BYTES:
                        del body[MAX_BYTES:]
                        break
                encoding = response.charset_encoding or "utf-8"
                return Page(
                    url=url,
                    status=response.status_code,
                    content_type=response.headers.get("content-type", "").split(";")[0].strip().lower(),
                    text=body.decode(encoding, "replace") if _known(encoding) else body.decode("utf-8", "replace"),
                )
            finally:
                response.close()
        raise Blocked("too many redirects")
    finally:
        if own_client:
            client.close()


def _known(encoding):
    try:
        "".encode(encoding)
        return True
    except LookupError:
        return False
