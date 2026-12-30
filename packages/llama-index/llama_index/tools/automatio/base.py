"""Automatio tool spec."""

from llama_index.core.schema import Document
from llama_index.core.tools.tool_spec.base import BaseToolSpec

from automatio import Automatio


class AutomatioToolSpec(BaseToolSpec):
    """Give a task to an Automatio agent, search the web, read a page, take a screenshot."""

    spec_functions = ["run_task", "search", "read_page", "screenshot"]

    def __init__(self, api_key: str | None = None, max_wait: float = 600.0) -> None:
        """
        Args:
            api_key: An Automatio API key. Default: the environment variable AUTOMATIO_API_KEY.
            max_wait: Seconds to wait for a task. After that it comes back with the status "running" and goes on.
        """
        self.client = Automatio(api_key)
        self.max_wait = max_wait

    def run_task(self, goal: str) -> dict:
        """
        Give a task to a separate agent and get its written result. It searches the web, opens pages and
        reads them in its own context. Suited to work that takes many searches and pages. It can take several minutes.

        Args:
            goal: What should be done, with every fact the agent needs. It does not see this conversation.
        """
        task = self.client.run_task(goal, max_wait=self.max_wait)
        return {"task_id": task.id, "status": task.status, "result": task.result}

    def search(self, query: str, country: str | None = None) -> list[Document]:
        """
        Search the web. Returns the title, address and a short preview of each page.

        Args:
            query: The words to search for.
            country: Two-letter country code for local results, for example de.
        """
        return [
            Document(text=row.description or row.title, metadata={"title": row.title, "url": row.url})
            for row in self.client.search(query, country=country or None)
        ]

    def read_page(self, url: str) -> Document:
        """
        Read one web page. Returns its main content as Markdown.

        Args:
            url: The full address of the page.
        """
        page = self.client.read_page(url)
        return Document(text=page.content, metadata={"title": page.title or "", "url": page.url or url})

    def screenshot(self, url: str, full_page: bool = False) -> dict:
        """
        Take a screenshot of a web page. Returns a link to the picture and when the link stops working.

        Args:
            url: The full address of the page.
            full_page: The whole page and not only the first screen.
        """
        shot = self.client.screenshot(url, full_page=full_page)
        return {"screenshot_url": shot.screenshot_url, "title": shot.title, "expires_at": shot.expires_at}
