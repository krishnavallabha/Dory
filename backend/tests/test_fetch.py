import httpx
import pytest

from app import fetch
from app.fetch import Blocked, safe_get

PUBLIC = "93.184.216.34"


def resolver(table):
    """A fake DNS: table maps host name to a list of addresses."""

    def resolve(host, port, proto=None):
        if host not in table:
            raise OSError("not found")
        return [(None, None, None, "", (address, port)) for address in table[host]]

    return resolve


def client_for(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def ok_page(text="hello", status=200, **headers):
    return httpx.Response(status, text=text, headers={"content-type": "text/html; charset=utf-8", **headers})


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://localhost/",
        "http://10.0.0.5/",
        "http://192.168.1.1/admin",
        "http://172.16.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://100.64.0.1/",
        "http://0.0.0.0/",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://[64:ff9b::7f00:1]/",
        "http://[2002:7f00:1::]/",
        "http://[::127.0.0.1]/",
        "http://[2001:0:4136:e378:8000:63bf:80ff:fffe]/",
        "http://[fe80::1]/",
        "http://[fd00::1]/",
        "http://224.0.0.1/",
    ],
)
def test_local_private_and_metadata_addresses_blocked(url):
    calls = []
    table = {"localhost": ["127.0.0.1"]}
    with pytest.raises(Blocked):
        safe_get(url, client_for(lambda r: calls.append(r) or ok_page()), resolve=lambda h, p, proto=None: (
            [(None, None, None, "", (h, p))] if h != "localhost" else resolver(table)(h, p)
        ))
    assert calls == []


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "http://user:pass@example.com/",
        "http://example.com:22/",
        "http://example.com:8080/",
        "http://example.com:bad/",
        "http:///nohost",
    ],
)
def test_bad_links_blocked(url):
    with pytest.raises(Blocked):
        safe_get(url, client_for(lambda r: ok_page()), resolve=resolver({"example.com": [PUBLIC]}))


def test_name_that_resolves_to_private_address_blocked():
    with pytest.raises(Blocked):
        safe_get("https://evil.example/", client_for(lambda r: ok_page()), resolve=resolver({"evil.example": ["10.1.2.3"]}))


def test_any_private_answer_blocks_even_with_a_public_one():
    resolve = resolver({"mixed.example": [PUBLIC, "127.0.0.1"]})
    with pytest.raises(Blocked):
        safe_get("https://mixed.example/", client_for(lambda r: ok_page()), resolve=resolve)


def test_unknown_host_blocked():
    with pytest.raises(Blocked, match="not found"):
        safe_get("https://nowhere.example/", client_for(lambda r: ok_page()), resolve=resolver({}))


def test_public_page_is_fetched_from_the_checked_address():
    seen = []

    def handler(request):
        seen.append(request)
        return ok_page("<h1>Apply</h1>")

    page = safe_get("https://jobs.example.com/apply?id=7#top", client_for(handler), resolve=resolver({"jobs.example.com": [PUBLIC]}))
    assert page.text == "<h1>Apply</h1>"
    assert page.url == "https://jobs.example.com/apply?id=7#top"
    assert page.status == 200 and page.content_type == "text/html"
    request = seen[0]
    assert request.url.host == PUBLIC  # pinned to the address that was checked
    assert request.url.path == "/apply" and request.url.query == b"id=7"
    assert request.headers["host"] == "jobs.example.com"
    assert request.extensions["sni_hostname"] == "jobs.example.com"


def test_redirect_to_private_address_blocked():
    resolve = resolver({"short.example": [PUBLIC], "inside.example": ["192.168.0.10"]})
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(302, headers={"location": "http://inside.example/secret"})

    with pytest.raises(Blocked):
        safe_get("https://short.example/x", client_for(handler), resolve=resolve)
    assert len(calls) == 1  # the private address was never contacted


@pytest.mark.parametrize("location", ["http://127.0.0.1/", "http://169.254.169.254/", "file:///etc/passwd"])
def test_redirect_to_literal_local_address_blocked(location):
    resolve = lambda h, p, proto=None: [(None, None, None, "", ((PUBLIC if h == "short.example" else h), p))]
    with pytest.raises(Blocked):
        safe_get("https://short.example/x", client_for(lambda r: httpx.Response(301, headers={"location": location})), resolve=resolve)


def test_relative_redirect_followed():
    def handler(request):
        if request.url.path == "/old":
            return httpx.Response(301, headers={"location": "/new"})
        return ok_page("moved here")

    page = safe_get("https://site.example/old", client_for(handler), resolve=resolver({"site.example": [PUBLIC]}))
    assert page.text == "moved here"
    assert page.url == "https://site.example/new"


def test_redirect_loop_stops():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(302, headers={"location": "/again"})

    with pytest.raises(Blocked, match="too many redirects"):
        safe_get("https://loop.example/", client_for(handler), resolve=resolver({"loop.example": [PUBLIC]}))
    assert len(calls) == fetch.MAX_REDIRECTS + 1


def test_big_body_is_cut(monkeypatch):
    monkeypatch.setattr(fetch, "MAX_BYTES", 10)
    page = safe_get("https://big.example/", client_for(lambda r: ok_page("x" * 1000)), resolve=resolver({"big.example": [PUBLIC]}))
    assert page.text == "x" * 10


def test_ipv6_public_address_is_bracketed():
    seen = []
    resolve = resolver({"v6.example": ["2606:4700::1111"]})
    safe_get("https://v6.example/", client_for(lambda r: seen.append(r) or ok_page()), resolve=resolve)
    assert seen[0].url.host == "2606:4700::1111"
    assert seen[0].headers["host"] == "v6.example"
