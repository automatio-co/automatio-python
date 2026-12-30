import json

import httpx
from automatio import Automatio
from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai_automatio import AutomatioToolset

NAMES = ["automatio_run_task", "automatio_search", "automatio_read_page", "automatio_screenshot"]


def toolset(status, body, calls):
    def api(request):
        calls.append(json.loads(request.content))
        return httpx.Response(status, json=body)

    return AutomatioToolset(client=Automatio("aut_test_FAKE_key", transport=httpx.MockTransport(api)))


def ask(tools):
    """An agent whose scripted model searches once, then repeats what came back."""

    def model(messages, info):
        assert [tool.name for tool in info.function_tools] == NAMES
        assert all(tool.description for tool in info.function_tools)
        if len(messages) == 1:
            return ModelResponse(parts=[ToolCallPart("automatio_search", {"query": "x"})])
        return ModelResponse(parts=[TextPart(str(messages[-1].parts[0].content))])

    return Agent(FunctionModel(model), toolsets=[tools]).run_sync("go").output


def test_an_agent_calls_a_tool():
    calls = []
    found = {"success": True, "data": {"results": [{"title": "Found", "url": "https://a.example"}]}}
    assert "https://a.example" in ask(toolset(200, found, calls))
    assert calls == [{"query": "x"}]


def test_a_refusal_reaches_the_model():
    assert "Out of credits." in ask(toolset(402, {"error": "Out of credits."}, []))


def test_without_a_key_the_answer_says_where_to_make_one(monkeypatch):
    monkeypatch.delenv("AUTOMATIO_API_KEY", raising=False)
    assert "automatio.ai/integrations" in ask(AutomatioToolset())
