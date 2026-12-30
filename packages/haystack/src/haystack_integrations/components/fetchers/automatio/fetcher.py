import asyncio
import logging
from typing import Any

from haystack import Document, component, default_from_dict, default_to_dict
from haystack.utils import Secret, deserialize_secrets_inplace

from automatio import AsyncAutomatio, Automatio, AutomatioError, Page

logger = logging.getLogger(__name__)


@component
class AutomatioFetcher:
    """Reads web pages with Automatio and returns their main content as Markdown documents.

    ```python
    from haystack_integrations.components.fetchers.automatio import AutomatioFetcher

    print(AutomatioFetcher().run(urls=["https://example.com"])["documents"][0].content)
    ```
    """

    def __init__(
        self,
        api_key: Secret = Secret.from_env_var("AUTOMATIO_API_KEY"),  # noqa: B008
        raise_on_failure: bool = True,
    ) -> None:
        """
        :param api_key: An Automatio API key that may read pages.
        :param raise_on_failure: False leaves out a page that could not be read and logs a warning.
        """
        self.api_key = api_key
        self.raise_on_failure = raise_on_failure

    def to_dict(self) -> dict[str, Any]:
        """Serializes the component. The key itself is never part of it."""
        return default_to_dict(self, api_key=self.api_key.to_dict(), raise_on_failure=self.raise_on_failure)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AutomatioFetcher":
        """Deserializes the component."""
        deserialize_secrets_inplace(data["init_parameters"], keys=["api_key"])
        return default_from_dict(cls, data)

    def _failed(self, url: str, error: AutomatioError) -> None:
        if self.raise_on_failure:
            raise error
        logger.warning("Could not read %s: %s", url, error)

    @staticmethod
    def _document(url: str, page: Page) -> Document:
        return Document(content=page.content, meta={"url": page.url or url, "title": page.title})

    @component.output_types(documents=list[Document])
    def run(self, urls: list[str]) -> dict[str, list[Document]]:
        """
        :param urls: The addresses of the pages.
        :returns: `documents`, one for each page that was read.
        """
        client = Automatio(self.api_key.resolve_value())
        documents = []
        for url in urls:
            try:
                documents.append(self._document(url, client.read_page(url)))
            except AutomatioError as error:
                self._failed(url, error)
        return {"documents": documents}

    @component.output_types(documents=list[Document])
    async def run_async(self, urls: list[str]) -> dict[str, list[Document]]:
        """The same as `run`; reads up to five pages at once."""
        client = AsyncAutomatio(self.api_key.resolve_value())
        slots = asyncio.Semaphore(5)

        async def read(url: str) -> Document | None:
            async with slots:
                try:
                    return self._document(url, await client.read_page(url))
                except AutomatioError as error:
                    self._failed(url, error)
                    return None

        found = await asyncio.gather(*(read(url) for url in urls))
        return {"documents": [document for document in found if document]}
