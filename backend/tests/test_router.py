import json

import httpx
import pytest

from app import router

MESSAGES = [{"role": "user", "content": "hi"}]


@pytest.fixture(autouse=True)
def two_providers(monkeypatch):
    for n in range(1, router.MAX_PROVIDERS + 1):
        for field in ("BASE_URL", "API_KEY", "MODEL"):
            monkeypatch.delenv(f"LLM_{n}_{field}", raising=False)
    monkeypatch.setenv("LLM_1_BASE_URL", "https://one.test/v1/")
    monkeypatch.setenv("LLM_1_API_KEY", "key1")
    monkeypatch.setenv("LLM_1_MODEL", "m1")
    monkeypatch.setenv("LLM_2_BASE_URL", "https://two.test/v1")
    monkeypatch.setenv("LLM_2_API_KEY", "key2")
    monkeypatch.setenv("LLM_2_MODEL", "m2")


def reply(text):
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


def fake_client(answers):
    """answers maps host to a Response or an exception to raise."""
    calls = []

    def handler(request):
        calls.append(request)
        answer = answers[request.url.host]
        if isinstance(answer, Exception):
            raise answer
        return answer

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


def upper(text):
    if text == "bad":
        raise ValueError("does not fit the schema")
    return text.upper()


def test_first_provider_answers(monkeypatch):
    client, calls = fake_client({"one.test": reply("ok")})
    assert router.complete(MESSAGES, upper, client) == "OK"
    assert len(calls) == 1
    request = calls[0]
    assert str(request.url) == "https://one.test/v1/chat/completions"
    assert request.headers["Authorization"] == "Bearer key1"
    assert json.loads(request.content) == {"model": "m1", "messages": MESSAGES, "temperature": 0}


@pytest.mark.parametrize(
    "first",
    [
        httpx.Response(429, json={"error": "rate limited"}),
        httpx.Response(500),
        httpx.ReadTimeout("slow"),
        httpx.ConnectError("off"),
        reply("bad"),
        httpx.Response(200, json={"unexpected": True}),
        httpx.Response(200, text="not json"),
    ],
)
def test_moves_on_to_second_provider(first):
    client, calls = fake_client({"one.test": first, "two.test": reply("ok")})
    assert router.complete(MESSAGES, upper, client) == "OK"
    assert [request.url.host for request in calls] == ["one.test", "two.test"]


def test_first_switched_off(monkeypatch):
    monkeypatch.setenv("LLM_1_API_KEY", "")
    client, calls = fake_client({"two.test": reply("ok")})
    assert router.complete(MESSAGES, upper, client) == "OK"
    assert [request.url.host for request in calls] == ["two.test"]


def test_all_fail():
    client, _ = fake_client({"one.test": httpx.Response(429), "two.test": reply("bad")})
    with pytest.raises(router.AllProvidersFailed) as error:
        router.complete(MESSAGES, upper, client)
    assert "LLM_1: HTTPStatusError 429" in str(error.value)
    assert "key1" not in str(error.value)


def test_none_configured(monkeypatch):
    for n in (1, 2):
        monkeypatch.delenv(f"LLM_{n}_MODEL")
    with pytest.raises(router.AllProvidersFailed, match="no AI provider"):
        router.complete(MESSAGES, upper, fake_client({})[0])
