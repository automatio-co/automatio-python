import asyncio

import pytest
from automatio import AsyncAutomatio, Automatio, AutomatioError, Page, SearchResult, Task
from haystack import Pipeline
from haystack.utils import Secret
from haystack_integrations.components.connectors.automatio import AutomatioTask
from haystack_integrations.components.fetchers.automatio import AutomatioFetcher
from haystack_integrations.components.websearch.automatio import AutomatioWebSearch


@pytest.fixture(autouse=True)
def api(monkeypatch):
    monkeypatch.setenv("AUTOMATIO_API_KEY", "aut_test_FAKE_key")
    calls = []

    def search(query, **options):
        calls.append((query, options))
        return [SearchResult("a", "https://a.example", "about a", "2026-01-01"), SearchResult("b", "https://b.example")]

    def read_page(url):
        if "b." in url:
            raise AutomatioError("The page did not open.")
        return Page(url, "a", "# a")

    def run_task(goal, max_wait):
        calls.append((goal, max_wait))
        return Task("job", "completed", "Three.")

    for name, call in {"search": search, "read_page": read_page, "run_task": run_task}.items():
        monkeypatch.setattr(Automatio, name, lambda self, *a, _call=call, **k: _call(*a, **k))

        async def later(self, *a, _call=call, **k):
            return _call(*a, **k)

        monkeypatch.setattr(AsyncAutomatio, name, later)
    return calls


def test_a_pipeline_searches_and_reads_and_survives_yaml(api):
    pipeline = Pipeline()
    pipeline.add_component("search", AutomatioWebSearch(top_k=1, country="de"))
    pipeline.add_component("read", AutomatioFetcher())
    pipeline.connect("search.links", "read.urls")
    text = pipeline.dumps()
    assert "FAKE" not in text
    result = Pipeline.loads(text).run({"search": {"query": "heat pumps"}}, include_outputs_from={"search"})
    assert result["read"]["documents"][0].content == "# a"
    assert result["search"]["documents"][0].meta == {"title": "a", "link": "https://a.example", "date": "2026-01-01"}
    assert api == [("heat pumps", {"country": "de", "language": None})]


def test_a_page_that_does_not_open():
    urls = ["https://a.example", "https://b.example"]
    with pytest.raises(AutomatioError):
        AutomatioFetcher().run(urls=urls)
    quiet = AutomatioFetcher(raise_on_failure=False)
    assert len(quiet.run(urls=urls)["documents"]) == 1
    assert len(asyncio.run(quiet.run_async(urls=urls))["documents"]) == 1


def test_a_task(api):
    expected = {"result": "Three.", "status": "completed", "task_id": "job"}
    task = AutomatioTask.from_dict(AutomatioTask(max_wait=5).to_dict())
    assert task.run(goal="x") == expected
    assert asyncio.run(task.run_async(goal="x")) == expected
    assert api == [("x", 5), ("x", 5)]


def test_a_typed_key_is_never_saved():
    with pytest.raises(ValueError):
        AutomatioTask(api_key=Secret.from_token("aut_test_FAKE_key")).to_dict()


def test_search_as_a_tool():
    from haystack.tools import ComponentTool

    tool = ComponentTool(component=AutomatioWebSearch(), name="web_search")
    assert tool.parameters["required"] == ["query"]
    assert tool.invoke(query="x")["links"] == ["https://a.example", "https://b.example"]
