import asyncio

import pytest
from automatio import AutomatioError, Page, Screenshot, SearchResult, Task
from llama_index.core.tools.tool_spec.base import BaseToolSpec
from llama_index.tools.automatio import AutomatioToolSpec


class Client:
    def run_task(self, goal, max_wait):
        return Task("job", "completed", f"{goal} {max_wait}")

    def search(self, query, country):
        return [SearchResult("a", "https://a.example", None)]

    def read_page(self, url):
        raise AutomatioError("Automatio (402): Out of credits.", 402)

    def screenshot(self, url, full_page):
        return Screenshot("s", "t", "e")


@pytest.fixture
def spec():
    spec = AutomatioToolSpec(api_key="aut_test_FAKE_key", max_wait=5)
    spec.client = Client()
    return spec


def test_it_is_a_tool_spec(spec):
    assert isinstance(spec, BaseToolSpec)
    tools = {tool.metadata.name: tool for tool in spec.to_tool_list()}
    assert list(tools) == ["run_task", "search", "read_page", "screenshot"]
    assert tools["search"].metadata.get_parameters_dict()["required"] == ["query"]


def test_the_tools_run(spec):
    task, search, _read, shot = spec.to_tool_list()
    assert task.call(goal="x").raw_output == {"task_id": "job", "status": "completed", "result": "x 5"}
    assert search.call(query="x").raw_output[0].metadata["url"] == "https://a.example"
    assert asyncio.run(shot.acall(url="https://a.example")).raw_output["screenshot_url"] == "s"


def test_an_agent_reads_a_page(spec):
    spec.client.read_page = lambda url: Page(url, "a", "# a")
    document = spec.to_tool_list()[2].call(url="https://a.example").raw_output
    assert (document.text, document.metadata["title"]) == ("# a", "a")
