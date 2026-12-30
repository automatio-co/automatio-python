"""Puts the plain functions into one framework and lets the framework call one of them.

python frameworks/check.py <framework>. The API is a fake one, so this needs no key.
"""

import asyncio
import inspect
import json
import sys

import httpx
from automatio import Automatio
from automatio.tools import agent_tools

calls = []


def api(request):
    calls.append(json.loads(request.content))
    return httpx.Response(
        200, json={"success": True, "data": {"results": [{"title": "Found", "url": "https://a.example"}]}}
    )


tools = agent_tools(client=Automatio("aut_test_FAKE_key", transport=httpx.MockTransport(api)))
search = tools[1]
NAMES = ["automatio_run_task", "automatio_search", "automatio_read_page", "automatio_screenshot"]


async def pydantic_ai():
    from pydantic_ai import Agent
    from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
    from pydantic_ai.models.function import FunctionModel

    def model(messages, info):
        assert [tool.name for tool in info.function_tools] == NAMES
        if len(messages) == 1:
            return ModelResponse(parts=[ToolCallPart("automatio_search", {"query": "x"})])
        return ModelResponse(parts=[TextPart(str(messages[-1].parts[0].content))])

    return (await Agent(FunctionModel(model), tools=tools).run("go")).output


async def google_adk():
    from google.adk.agents import Agent
    from google.adk.tools import FunctionTool

    agent = Agent(name="researcher", model="gemini-flash-latest", tools=tools)
    ready = await agent.canonical_tools()
    assert [tool.name for tool in ready] == NAMES
    for tool in ready:
        assert isinstance(tool, FunctionTool) and tool._get_declaration().name == tool.name
    return await ready[1].run_async(args={"query": "x"}, tool_context=None)


async def openai_agents():
    from agents import Agent, Runner, function_tool
    from agents.items import ModelResponse
    from agents.models.interface import Model
    from agents.usage import Usage
    from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText

    class Scripted(Model):
        async def get_response(self, *args, **kwargs):
            items = kwargs.get("input", args[1] if len(args) > 1 else None)
            back = (
                [i for i in items if isinstance(i, dict) and i.get("type") == "function_call_output"]
                if isinstance(items, list)
                else []
            )
            if back:
                text = ResponseOutputText(type="output_text", text=str(back[0]["output"]), annotations=[])
                output = [
                    ResponseOutputMessage(id="m", type="message", role="assistant", status="completed", content=[text])
                ]
            else:
                output = [
                    ResponseFunctionToolCall(
                        type="function_call",
                        call_id="1",
                        name="automatio_search",
                        arguments='{"query": "x", "country": null}',
                    )
                ]
            return ModelResponse(output=output, usage=Usage(), response_id=None)

        def stream_response(self, *args, **kwargs):
            raise NotImplementedError

    agent = Agent(name="Researcher", model=Scripted(), tools=[function_tool(tool) for tool in tools])
    return (await Runner.run(agent, "go")).final_output


async def strands():
    import strands

    agent = strands.Agent(tools=[strands.tool(tool) for tool in tools], callback_handler=None)
    assert sorted(agent.tool_names) == sorted(NAMES)
    return agent.tool.automatio_search(query="x")


async def smolagents():
    import smolagents

    ready = [smolagents.tool(tool) for tool in tools]
    assert [tool.name for tool in ready] == NAMES
    return ready[1](query="x")


async def camel():
    from camel.toolkits import FunctionTool

    ready = [FunctionTool(tool) for tool in tools]
    assert [tool.get_function_name() for tool in ready] == NAMES
    for tool in ready:
        tool.get_openai_tool_schema()
    return ready[1](query="x")


async def ag2():
    from ag2 import Agent
    from ag2.events import ToolCallEvent
    from ag2.testing import TestConfig, TrackingConfig

    config = TrackingConfig(TestConfig(ToolCallEvent(name="automatio_search", arguments='{"query": "x"}'), "done"))
    assert (await Agent("researcher", config=config, tools=tools).ask("go")).body == "done"
    return config.calls[1].messages


async def agno():
    from agno.agent import Agent
    from agno.tools import Function

    Agent(tools=tools)
    ready = [Function.from_callable(tool) for tool in tools]
    assert [tool.name for tool in ready] == NAMES
    return ready[1].entrypoint(query="x")


async def agent_framework():
    from agent_framework import tool

    ready = [tool(function) for function in tools]
    assert [item.name for item in ready] == NAMES
    return [content.to_dict() for content in await ready[1].invoke(arguments={"query": "x"})]


name = sys.argv[1]
result = asyncio.run(globals()[name]())
assert "https://a.example" in str(result), result
assert calls == [{"query": "x"}], calls
assert all(inspect.getdoc(tool) for tool in tools)
print(name, "ok")
