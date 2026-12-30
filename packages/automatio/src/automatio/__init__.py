"""Client for the Automatio API (https://automatio.ai)."""

from automatio._client import AsyncAutomatio, Automatio
from automatio._types import AutomatioError, Page, Screenshot, SearchResult, Task

__all__ = [
    "AsyncAutomatio",
    "Automatio",
    "AutomatioError",
    "Page",
    "Screenshot",
    "SearchResult",
    "Task",
]
