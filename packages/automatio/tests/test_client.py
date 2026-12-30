import asyncio
import json

import automatio._client as module
import httpx
import pytest
from automatio import AsyncAutomatio, Automatio, AutomatioError, Page, Screenshot, SearchResult, Task
from automatio.tools import agent_tools

KEY = "aut_test_FAKE_key"


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    waits = []
    monkeypatch.setattr(module.time, "sleep", waits.append)

    async def pause(seconds):
        waits.append(seconds)

    monkeypatch.setattr(module.asyncio, "sleep", pause)
    return waits


class Caller:
    """Runs the same call on the plain and on the async client."""

    def __init__(self, kind, answers):
        self.calls = []

        def answer(request):
            self.calls.append(request)
            found = answers[min(len(self.calls), len(answers)) - 1]
            if isinstance(found, Exception):
                raise found
            status, body, *headers = found
            content = body if isinstance(body, str) else json.dumps(body)
            return httpx.Response(status, text=content, headers=headers[0] if headers else None)

        self.kind = kind
        self.client = {"plain": Automatio, "async": AsyncAutomatio}[kind](KEY, transport=httpx.MockTransport(answer))

    def __call__(self, name, *args, **kwargs):
        result = getattr(self.client, name)(*args, **kwargs)
        return asyncio.run(result) if self.kind == "async" else result

    def body(self, index):
        return json.loads(self.calls[index].content)


@pytest.fixture(params=["plain", "async"])
def client(request):
    return lambda *answers: Caller(request.param, answers)


def test_a_task_is_started_once_and_waited_for(client):
    call = client(
        (202, {"jobId": "job/1"}),
        (200, {"status": "running"}),
        (200, {"status": "completed", "result": "Three.", "creditsSpent": 9}),
    )
    assert call("run_task", "How many?") == Task("job/1", "completed", "Three.", 9)
    first, second, _third = call.calls
    assert (first.method, str(first.url)) == ("POST", "https://automatio.ai/api/v1/agent")
    assert first.headers["authorization"] == f"Bearer {KEY}"
    assert set(call.body(0)) == {"goal", "idempotencyKey"}
    assert (second.method, str(second.url)) == ("GET", "https://automatio.ai/api/v1/agent/job%2F1")


def test_a_repeated_start_keeps_its_key(client):
    call = client(httpx.ConnectError("reset"), (503, {}), (202, {"jobId": "a"}))
    call("start_task", "x")
    call("start_task", "x")
    keys = [call.body(i)["idempotencyKey"] for i in range(4)]
    assert keys[0] == keys[1] == keys[2] != keys[3]


def test_own_values_are_sent(client):
    call = client((202, {"jobId": "a"}))
    call("start_task", "x", conversation_id="c", model="m", idempotency_key="order-7")
    assert call.body(0) == {"goal": "x", "conversationId": "c", "model": "m", "idempotencyKey": "order-7"}


def test_a_task_longer_than_the_wait_comes_back_running(client):
    call = client((200, {"status": "running"}))
    assert call("wait_for_task", "slow", max_wait=0).status == "running"
    assert len(call.calls) == 1


def test_a_refusal_says_what_fixes_it_and_is_not_repeated(client):
    call = client(
        (402, {"error": "Out of credits.", "remedy": {"action": "Add credits.", "url": "https://automatio.ai/pricing"}})
    )
    with pytest.raises(AutomatioError) as error:
        call("search", "x")
    assert str(error.value) == "Automatio (402): Out of credits. Add credits. https://automatio.ai/pricing"
    assert error.value.status == 402
    assert len(call.calls) == 1


@pytest.mark.parametrize("failure", [(502, "<html>"), httpx.ReadTimeout("slow")])
def test_a_paid_call_is_never_repeated_after_a_failure(client, failure):
    call = client(failure)
    with pytest.raises(AutomatioError):
        call("read_page", "https://example.com")
    assert len(call.calls) == 1


def test_429_waits_as_long_as_the_server_says(client, no_waiting):
    call = client(
        (429, {}, {"retry-after": "7"}),
        (200, {"success": True, "data": {"results": [{"title": "a", "url": "u", "content": ""}]}}),
    )
    assert call("search", "x", country="de") == [SearchResult("a", "u")]
    assert no_waiting == [7.0]
    assert call.body(1) == {"query": "x", "country": "de"}


def test_page_and_screenshot(client):
    page = client((200, {"success": True, "data": {"url": "u", "title": "t", "content": "c", "length": 1}}))
    assert page("read_page", "u") == Page("u", "t", "c")
    shot = client((200, {"success": True, "data": {"screenshotUrl": "s", "title": "t", "expiresAt": "e"}}))
    assert shot("screenshot", "u", device="mobile", full_page=True) == Screenshot("s", "t", "e")
    assert shot.body(0) == {"url": "u", "device": "mobile", "fullPage": True}


def test_a_tool_that_failed_is_an_error(client):
    with pytest.raises(AutomatioError, match="did not open"):
        client((200, {"success": False, "error": "The page did not open."}))("read_page", "u")


def test_a_redirect_is_not_followed(client):
    call = client((302, "", {"location": "https://example.com"}))
    with pytest.raises(AutomatioError):
        call("me")
    assert len(call.calls) == 1


def test_without_a_key_nothing_is_sent(monkeypatch):
    monkeypatch.delenv("AUTOMATIO_API_KEY", raising=False)
    with pytest.raises(AutomatioError, match="Create a key at"):
        Automatio().me()


def test_the_functions_for_a_model_return_plain_data_and_readable_errors():
    good = Caller("plain", [(200, {"success": True, "data": {"results": [{"title": "a", "url": "u"}]}})])
    _task, search, read, _shot = agent_tools(client=good.client)
    assert search("x", "") == {"results": [{"title": "a", "url": "u", "description": None, "date": None}]}
    assert good.body(0) == {"query": "x"}
    bad = Caller("plain", [(402, {"error": "Out of credits."})])
    assert agent_tools(client=bad.client)[2]("https://example.com") == {"error": "Automatio (402): Out of credits."}
