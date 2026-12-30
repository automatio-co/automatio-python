"""Automatio tools for Strands Agents."""

from automatio import Automatio
from automatio.tools import agent_tools
from strands import tool
from strands.tools.decorator import DecoratedFunctionTool

__all__ = ["automatio_tools"]


def automatio_tools(
    api_key: str | None = None, *, max_wait: float = 600.0, client: Automatio | None = None
) -> list[DecoratedFunctionTool]:
    """Return four tools: run a task, search the web, read a page and take a screenshot.

    Args:
        api_key: An Automatio API key. Without it, ``AUTOMATIO_API_KEY`` is read.
        max_wait: Seconds to wait for a task. After that it comes back with the status "running" and goes on.
        client: A client of your own instead of a key.
    """
    return [tool(function) for function in agent_tools(api_key, max_wait=max_wait, client=client)]
