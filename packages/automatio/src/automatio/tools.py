"""The calls as plain functions with types and docstrings.

Most agent frameworks turn such a function into a tool, some with a wrapper of their own.
"""

from dataclasses import asdict
from typing import Any, Callable, Optional

from automatio._client import Automatio
from automatio._types import AutomatioError


def agent_tools(
    api_key: Optional[str] = None,
    *,
    max_wait: float = 600.0,
    client: Optional[Automatio] = None,
) -> list[Callable[..., Any]]:
    """Return ``automatio_run_task``, ``automatio_search``, ``automatio_read_page`` and ``automatio_screenshot``.

    A task that takes longer than ``max_wait`` seconds comes back with the status "running" and goes on.
    A refused call returns ``{"error": ...}``, so the model reads why and what fixes it.
    """
    automatio = client or Automatio(api_key)

    def answer(call: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        try:
            return call()
        except AutomatioError as error:
            return {"error": str(error)}

    def automatio_run_task(goal: str) -> dict[str, Any]:
        """Give a task to a separate agent and get its written result.

        It searches the web, opens pages and reads them in its own context. Suited to work that
        takes many searches and pages. It can take several minutes.

        Args:
            goal: What should be done, with every fact the agent needs. It does not see this conversation.

        Returns:
            The id, status, result and credits_spent of the task.
        """
        return answer(lambda: asdict(automatio.run_task(goal, max_wait=max_wait)))

    def automatio_search(query: str, country: Optional[str] = None) -> dict[str, Any]:
        """Search the web.

        Args:
            query: The words to search for.
            country: Two-letter country code for local results, for example de.

        Returns:
            The title, url, description and date of each page, as results.
        """
        return answer(lambda: {"results": [asdict(row) for row in automatio.search(query, country=country or None)]})

    def automatio_read_page(url: str) -> dict[str, Any]:
        """Read one web page.

        Args:
            url: The full address of the page.

        Returns:
            The url, title and content (Markdown) of the page.
        """
        return answer(lambda: asdict(automatio.read_page(url)))

    def automatio_screenshot(url: str, full_page: bool = False) -> dict[str, Any]:
        """Take a screenshot of a web page.

        Args:
            url: The full address of the page.
            full_page: The whole page and not only the first screen.

        Returns:
            A link to the picture as screenshot_url, the title, and expires_at, when the link stops working.
        """
        return answer(lambda: asdict(automatio.screenshot(url, full_page=full_page)))

    return [automatio_run_task, automatio_search, automatio_read_page, automatio_screenshot]
