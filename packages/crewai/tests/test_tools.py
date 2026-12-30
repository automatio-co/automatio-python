import json

import httpx
from automatio import Automatio
from crewai import Agent, BaseLLM, Crew, Task
from crewai_automatio import automatio_tools

NAMES = ["automatio_run_task", "automatio_search", "automatio_read_page", "automatio_screenshot"]


class Scripted(BaseLLM):
    """Calls the search tool once, then repeats what came back."""

    def call(self, messages, tools=None, *args, **kwargs):
        results = [message["content"] for message in messages if message["role"] == "tool"]
        if results:
            return str(results[0])
        assert [tool["function"]["name"] for tool in tools] == NAMES
        return [{"id": "1", "function": {"name": "automatio_search", "arguments": '{"query": "x"}'}}]

    def supports_function_calling(self):
        return True


def client(status, body, calls):
    def api(request):
        calls.append(json.loads(request.content))
        return httpx.Response(status, json=body)

    return Automatio("aut_test_FAKE_key", transport=httpx.MockTransport(api))


def test_a_crew_calls_a_tool():
    calls = []
    found = {"success": True, "data": {"results": [{"title": "Found", "url": "https://a.example"}]}}
    tools = automatio_tools(client=client(200, found, calls))
    assert [tool.name for tool in tools] == NAMES
    agent = Agent(role="r", goal="g", backstory="b", llm=Scripted(model="scripted"), tools=tools)
    task = Task(description="d", expected_output="e", agent=agent)
    assert "https://a.example" in str(Crew(agents=[agent], tasks=[task]).kickoff())
    assert [call["query"] for call in calls] == ["x"]


def test_a_refusal_reaches_the_model():
    tools = automatio_tools(client=client(402, {"error": "Out of credits."}, []))
    assert "Out of credits." in tools[2].run(url="https://a.example")["error"]


def test_without_a_key_the_answer_says_where_to_make_one(monkeypatch):
    monkeypatch.delenv("AUTOMATIO_API_KEY", raising=False)
    assert "automatio.ai/integrations" in automatio_tools()[1].run(query="x")["error"]
