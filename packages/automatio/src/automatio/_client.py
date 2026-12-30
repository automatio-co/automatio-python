"""The client, without and with ``async``. Both send what the functions in the first half prepare."""

from __future__ import annotations

import asyncio
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote
from uuid import uuid4

import httpx

from automatio._types import AutomatioError, Page, Screenshot, SearchResult, Task

BASE_URL = "https://automatio.ai/api/v1"
KEYS_URL = "https://automatio.ai/integrations?tab=api-keys"
TIMEOUT_SECONDS = 90.0
MAX_TRIES = 3


@dataclass(frozen=True)
class _Request:
    method: str
    path: str
    body: dict[str, Any] | None = None
    #: False for a call that costs credits each time: it is repeated only when it was refused before it ran (429).
    repeatable: bool = True


def _headers(api_key: str | None) -> dict[str, str]:
    key = (os.environ.get("AUTOMATIO_API_KEY", "") if api_key is None else api_key).strip()
    if not key:
        raise AutomatioError(f"Set AUTOMATIO_API_KEY or pass api_key. Create a key at {KEYS_URL}")
    if not (key.isascii() and key.isprintable()):
        raise AutomatioError(f"The API key holds a character no key has. Copy it again from {KEYS_URL}")
    return {"authorization": f"Bearer {key}", "accept": "application/json"}


def _pause(request: _Request, response: httpx.Response | None, attempt: int) -> float | None:
    """Seconds to wait before the next try, or None when there is none."""
    if attempt >= MAX_TRIES:
        return None
    if response is None or response.status_code >= 500:
        return float(attempt) if request.repeatable else None
    if response.status_code != 429:
        return None
    try:
        return min(max(float(response.headers.get("retry-after", "")), 0.0), 60.0)
    except ValueError:
        return float(attempt)


def _json(response: httpx.Response) -> dict[str, Any] | None:
    try:
        body = response.json()
    except ValueError:
        return None
    return body if isinstance(body, dict) else None


def _refusal(response: httpx.Response) -> AutomatioError:
    body = _json(response) or {}
    said = body.get("error")
    remedy = body.get("remedy")
    remedy = remedy if isinstance(remedy, dict) else {}
    parts = [
        said if isinstance(said, str) else "The call was refused.",
        *(part for part in (remedy.get("action"), remedy.get("url")) if isinstance(part, str)),
    ]
    return AutomatioError(f"Automatio ({response.status_code}): {' '.join(parts)}", response.status_code)


def _failure(response: httpx.Response | None, error: Exception | None) -> AutomatioError:
    if response is not None:
        return _refusal(response)
    return AutomatioError(f"Could not reach Automatio: {type(error).__name__}")


def _body(response: httpx.Response) -> dict[str, Any]:
    body = _json(response)
    if body is None:
        raise AutomatioError("Automatio returned an answer in an unexpected shape.", response.status_code)
    return body


def _start(goal: str, conversation_id: str | None, model: str | None, idempotency_key: str | None) -> _Request:
    # One key for this call, so a repeat after a network failure returns the same task.
    body = {"goal": goal, "idempotencyKey": idempotency_key or f"python-{uuid4()}"}
    if conversation_id:
        body["conversationId"] = conversation_id
    if model:
        body["model"] = model
    return _Request("POST", "/agent", body)


def _task_id(body: dict[str, Any]) -> str:
    task_id = body.get("jobId")
    if not isinstance(task_id, str) or not task_id:
        raise AutomatioError("Automatio returned an answer without a task id.")
    return task_id


def _get(task_id: str) -> _Request:
    return _Request("GET", f"/agent/{quote(task_id, safe='')}")


def _task(task_id: str, body: dict[str, Any]) -> Task:
    return Task(task_id, body.get("status", ""), body.get("result"), body.get("creditsSpent") or 0)


def _tool(name: str, **params: Any) -> _Request:
    body = {key: value for key, value in params.items() if value is not None}
    return _Request("POST", f"/tools/{name}", body, repeatable=False)


def _data(body: dict[str, Any]) -> dict[str, Any]:
    data = body.get("data")
    if body.get("success") is False or not isinstance(data, dict):
        said = body.get("error")
        raise AutomatioError(said if isinstance(said, str) else "Automatio returned an answer without data.")
    return data


def _results(body: dict[str, Any]) -> list[SearchResult]:
    return [
        SearchResult(row.get("title") or "", row["url"], row.get("description") or None, row.get("date") or None)
        for row in _data(body).get("results") or []
        if row.get("url")
    ]


def _page(body: dict[str, Any]) -> Page:
    data = _data(body)
    return Page(data.get("url") or "", data.get("title"), data.get("content") or "")


def _picture(body: dict[str, Any]) -> Screenshot:
    data = _data(body)
    return Screenshot(data["screenshotUrl"], data.get("title"), data.get("expiresAt"))


class Automatio:
    """Client for the Automatio API.

    ``api_key`` defaults to the environment variable ``AUTOMATIO_API_KEY``.
    """

    def __init__(self, api_key: str | None = None, *, transport: httpx.BaseTransport | None = None) -> None:
        self._api_key = api_key
        self._transport = transport

    def _send(self, request: _Request) -> dict[str, Any]:
        headers = _headers(self._api_key)
        # httpx follows no redirects by default, so the key goes to automatio.ai only.
        with httpx.Client(timeout=TIMEOUT_SECONDS, transport=self._transport) as http:
            attempt = 1
            while True:
                response, error = None, None
                try:
                    response = http.request(request.method, BASE_URL + request.path, json=request.body, headers=headers)
                except httpx.TransportError as failure:
                    error = failure
                if response is not None and response.is_success:
                    return _body(response)
                pause = _pause(request, response, attempt)
                if pause is None:
                    raise _failure(response, error) from error
                time.sleep(pause)
                attempt += 1

    def start_task(
        self,
        goal: str,
        *,
        conversation_id: str | None = None,
        model: str | None = None,
        idempotency_key: str | None = None,
    ) -> str:
        """Start a task and return its id at once. Read it with ``get_task`` or ``wait_for_task``.

        ``conversation_id`` is the id of an earlier task, to continue its conversation. The same
        ``idempotency_key`` again returns the same task.
        """
        return _task_id(self._send(_start(goal, conversation_id, model, idempotency_key)))

    def get_task(self, task_id: str) -> Task:
        """The status of a task and, once it has ended, its result."""
        return _task(task_id, self._send(_get(task_id)))

    def wait_for_task(self, task_id: str, *, max_wait: float = 600.0, poll_interval: float = 4.0) -> Task:
        """Wait until a task stops running. After ``max_wait`` seconds it is returned as it is and keeps running."""
        deadline = time.monotonic() + max_wait
        while True:
            task = self.get_task(task_id)
            if task.status != "running" or time.monotonic() + poll_interval > deadline:
                return task
            time.sleep(poll_interval)

    def run_task(
        self,
        goal: str,
        *,
        conversation_id: str | None = None,
        model: str | None = None,
        idempotency_key: str | None = None,
        max_wait: float = 600.0,
        poll_interval: float = 4.0,
    ) -> Task:
        """Start a task and wait for it. Look at ``status``: a long task can come back still running."""
        task_id = self.start_task(goal, conversation_id=conversation_id, model=model, idempotency_key=idempotency_key)
        return self.wait_for_task(task_id, max_wait=max_wait, poll_interval=poll_interval)

    def search(self, query: str, *, country: str | None = None, language: str | None = None) -> list[SearchResult]:
        """Search the web. ``country`` and ``language`` are two-letter codes, for example "de"."""
        return _results(self._send(_tool("web_search", query=query, country=country, language=language)))

    def read_page(self, url: str) -> Page:
        """Read one page as Markdown."""
        return _page(self._send(_tool("web_read_url", url=url)))

    def screenshot(self, url: str, *, device: str | None = None, full_page: bool | None = None) -> Screenshot:
        """Take a picture of a page. ``device`` is "desktop", "tablet" or "mobile"."""
        return _picture(self._send(_tool("web_screenshot", url=url, device=device, fullPage=full_page)))

    def me(self) -> dict[str, Any]:
        """What the key may do and its limits. Free, so it is the call that tests a key."""
        return self._send(_Request("GET", "/me"))


class AsyncAutomatio:
    """The same client for ``async`` code."""

    def __init__(self, api_key: str | None = None, *, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._api_key = api_key
        self._transport = transport

    async def _send(self, request: _Request) -> dict[str, Any]:
        headers = _headers(self._api_key)
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS, transport=self._transport) as http:
            attempt = 1
            while True:
                response, error = None, None
                try:
                    response = await http.request(
                        request.method, BASE_URL + request.path, json=request.body, headers=headers
                    )
                except httpx.TransportError as failure:
                    error = failure
                if response is not None and response.is_success:
                    return _body(response)
                pause = _pause(request, response, attempt)
                if pause is None:
                    raise _failure(response, error) from error
                await asyncio.sleep(pause)
                attempt += 1

    async def start_task(
        self,
        goal: str,
        *,
        conversation_id: str | None = None,
        model: str | None = None,
        idempotency_key: str | None = None,
    ) -> str:
        """See :meth:`Automatio.start_task`."""
        return _task_id(await self._send(_start(goal, conversation_id, model, idempotency_key)))

    async def get_task(self, task_id: str) -> Task:
        """See :meth:`Automatio.get_task`."""
        return _task(task_id, await self._send(_get(task_id)))

    async def wait_for_task(self, task_id: str, *, max_wait: float = 600.0, poll_interval: float = 4.0) -> Task:
        """See :meth:`Automatio.wait_for_task`."""
        deadline = time.monotonic() + max_wait
        while True:
            task = await self.get_task(task_id)
            if task.status != "running" or time.monotonic() + poll_interval > deadline:
                return task
            await asyncio.sleep(poll_interval)

    async def run_task(
        self,
        goal: str,
        *,
        conversation_id: str | None = None,
        model: str | None = None,
        idempotency_key: str | None = None,
        max_wait: float = 600.0,
        poll_interval: float = 4.0,
    ) -> Task:
        """See :meth:`Automatio.run_task`."""
        task_id = await self.start_task(
            goal, conversation_id=conversation_id, model=model, idempotency_key=idempotency_key
        )
        return await self.wait_for_task(task_id, max_wait=max_wait, poll_interval=poll_interval)

    async def search(
        self, query: str, *, country: str | None = None, language: str | None = None
    ) -> list[SearchResult]:
        """See :meth:`Automatio.search`."""
        return _results(await self._send(_tool("web_search", query=query, country=country, language=language)))

    async def read_page(self, url: str) -> Page:
        """See :meth:`Automatio.read_page`."""
        return _page(await self._send(_tool("web_read_url", url=url)))

    async def screenshot(self, url: str, *, device: str | None = None, full_page: bool | None = None) -> Screenshot:
        """See :meth:`Automatio.screenshot`."""
        return _picture(await self._send(_tool("web_screenshot", url=url, device=device, fullPage=full_page)))

    async def me(self) -> dict[str, Any]:
        """See :meth:`Automatio.me`."""
        return await self._send(_Request("GET", "/me"))
