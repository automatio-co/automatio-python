"""What the calls return."""

from __future__ import annotations

from dataclasses import dataclass


class AutomatioError(Exception):
    """A refused or failed call. The message says what to do about it."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        #: The HTTP status, or None when no answer came.
        self.status = status


@dataclass(frozen=True)
class Task:
    """A task and, once it has ended, its result."""

    id: str
    #: running, awaiting_input, completed, failed or cancelled
    status: str
    result: str | None = None
    credits_spent: float = 0


@dataclass(frozen=True)
class SearchResult:
    """One page found by a search."""

    title: str
    url: str
    description: str | None = None
    date: str | None = None


@dataclass(frozen=True)
class Page:
    """A web page. ``content`` is Markdown."""

    url: str
    title: str | None
    content: str


@dataclass(frozen=True)
class Screenshot:
    """A picture of a page. The link stops working at ``expires_at``."""

    screenshot_url: str
    title: str | None = None
    expires_at: str | None = None
