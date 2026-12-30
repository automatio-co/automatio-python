import json

import httpx
from automatio import Automatio
from strands import Agent
from strands.models import Model
from strands_automatio import automatio_tools

NAMES = ["automatio_run_task", "automatio_search", "automatio_read_page", "automatio_screenshot"]


class Scripted(Model):
    """Calls the search tool once, then repeats what came back."""

    seen = None

    def update_config(self, **config): ...

    def get_config(self):
        return {}

    def structured_output(self, *args, **kwargs):
        raise NotImplementedError

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        self.seen = [spec["name"] for spec in tool_specs or []]
        result = next((part["toolResult"] for part in messages[-1]["content"] if "toolResult" in part), None)
        yield {"messageStart": {"role": "assistant"}}
        if result is None:
            yield {
                "contentBlockStart": {"start": {"toolUse": {"name": "automatio_search", "toolUseId": "1"}}},
            }
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps({"query": "x"})}}}}
        else:
            yield {"contentBlockStart": {"start": {}}}
            yield {"contentBlockDelta": {"delta": {"text": str(result["content"])}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "tool_use" if result is None else "end_turn"}}


def client(status, body, calls):
    def api(request):
        calls.append(json.loads(request.content))
        return httpx.Response(status, json=body)

    return Automatio("aut_test_FAKE_key", transport=httpx.MockTransport(api))


def test_an_agent_calls_a_tool():
    calls = []
    found = {"success": True, "data": {"results": [{"title": "Found", "url": "https://a.example"}]}}
    model = Scripted()
    agent = Agent(model=model, tools=automatio_tools(client=client(200, found, calls)), callback_handler=None)
    assert "https://a.example" in str(agent("go"))
    assert sorted(model.seen) == sorted(NAMES)
    assert calls == [{"query": "x"}]


def test_a_refusal_reaches_the_model():
    tools = automatio_tools(client=client(402, {"error": "Out of credits."}, []))
    assert "Out of credits." in tools[2](url="https://a.example")["error"]


def test_without_a_key_the_answer_says_where_to_make_one(monkeypatch):
    monkeypatch.delenv("AUTOMATIO_API_KEY", raising=False)
    assert "automatio.ai/integrations" in automatio_tools()[1](query="x")["error"]
