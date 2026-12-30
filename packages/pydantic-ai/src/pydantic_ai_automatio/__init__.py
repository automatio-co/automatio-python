"""Automatio tools for Pydantic AI."""

from typing import Any

from automatio import Automatio
from automatio.tools import agent_tools
from pydantic_ai.toolsets import FunctionToolset

__all__ = ["AutomatioToolset"]


class AutomatioToolset(FunctionToolset[Any]):
    """The tools ``automatio_run_task``, ``automatio_search``, ``automatio_read_page`` and ``automatio_screenshot``.

    Args:
        api_key: An Automatio API key. Without it, ``AUTOMATIO_API_KEY`` is read.
        max_wait: Seconds to wait for a task. After that it comes back with the status "running" and goes on.
        client: A client of your own instead of a key.
        **options: Passed on to ``FunctionToolset``, for example ``max_retries``.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        max_wait: float = 600.0,
        client: Automatio | None = None,
        **options: Any,
    ) -> None:
        super().__init__(agent_tools(api_key, max_wait=max_wait, client=client), **options)
