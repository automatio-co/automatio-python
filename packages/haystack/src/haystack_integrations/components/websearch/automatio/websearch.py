from typing import Any

from haystack import Document, component, default_from_dict, default_to_dict
from haystack.utils import Secret, deserialize_secrets_inplace

from automatio import AsyncAutomatio, Automatio, SearchResult


@component
class AutomatioWebSearch:
    """Searches the web with Automatio.

    Each document holds a short preview of a page. `AutomatioFetcher` reads the pages themselves.

    ```python
    from haystack_integrations.components.websearch.automatio import AutomatioWebSearch

    found = AutomatioWebSearch(top_k=5).run(query="heat pumps")
    print(found["links"])
    ```
    """

    def __init__(
        self,
        api_key: Secret = Secret.from_env_var("AUTOMATIO_API_KEY"),  # noqa: B008
        top_k: int | None = 10,
        country: str | None = None,
        language: str | None = None,
    ) -> None:
        """
        :param api_key: An Automatio API key that may search the web.
        :param top_k: The highest number of documents to return. None returns all.
        :param country: Two-letter country code for local results, for example "de".
        :param language: Two-letter language code of the results, for example "en".
        """
        self.api_key = api_key
        self.top_k = top_k
        self.country = country
        self.language = language

    def to_dict(self) -> dict[str, Any]:
        """Serializes the component. The key itself is never part of it."""
        return default_to_dict(
            self, api_key=self.api_key.to_dict(), top_k=self.top_k, country=self.country, language=self.language
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AutomatioWebSearch":
        """Deserializes the component."""
        deserialize_secrets_inplace(data["init_parameters"], keys=["api_key"])
        return default_from_dict(cls, data)

    def _output(self, found: list[SearchResult]) -> dict[str, Any]:
        found = found if self.top_k is None else found[: self.top_k]
        documents = [
            Document(
                content=row.description or row.title,
                meta={"title": row.title, "link": row.url, **({"date": row.date} if row.date else {})},
            )
            for row in found
        ]
        return {"documents": documents, "links": [row.url for row in found]}

    @component.output_types(documents=list[Document], links=list[str])
    def run(self, query: str) -> dict[str, Any]:
        """
        :param query: The words to search for.
        :returns: `documents` with a preview of each page, and `links` with the addresses.
        """
        client = Automatio(self.api_key.resolve_value())
        return self._output(client.search(query, country=self.country, language=self.language))

    @component.output_types(documents=list[Document], links=list[str])
    async def run_async(self, query: str) -> dict[str, Any]:
        """The same as `run`, without blocking the event loop."""
        client = AsyncAutomatio(self.api_key.resolve_value())
        return self._output(await client.search(query, country=self.country, language=self.language))
