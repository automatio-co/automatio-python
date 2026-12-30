# Automatio for Python

A small client for the [Automatio](https://automatio.ai) API: give an AI agent a task, search the web, read a page, take a screenshot. One dependency (`httpx`), typed, with and without `async`.

```bash
pip install automatio
```

Create an API key at [automatio.ai/integrations](https://automatio.ai/integrations?tab=api-keys) and set it as `AUTOMATIO_API_KEY`, or pass it to the client. For tasks, switch on agent runs for the key.

```python
from automatio import Automatio

automatio = Automatio()  # reads AUTOMATIO_API_KEY

task = automatio.run_task("Which three heat pump makers led the German market in 2025? Name your sources.")
print(task.status, task.result)
```

| Method | What it does |
|---|---|
| `run_task(goal)` | Starts a task and waits for its result |
| `start_task`, `get_task`, `wait_for_task` | The same in steps: start, look, wait |
| `search(query, country="de")` | Searches the web: title, address and a short preview of each page |
| `read_page(url)` | Reads one page as Markdown |
| `screenshot(url, device="mobile", full_page=True)` | Takes a picture of a page and returns a link to it |
| `me()` | What the key may do. Free, so it is the call that tests a key |

`AsyncAutomatio` has the same methods for `await`.

- **A task can take many minutes.** `run_task` waits up to 10 minutes (`max_wait`), then returns the task as it is. The task keeps running, and `wait_for_task(id)` picks it up again. There is no call that cancels a task.
- **Look at `status`.** A task can also end as `failed`, `cancelled` or `awaiting_input` (the agent asked a question; answer it in a new task with `conversation_id`).
- **A refused call raises an `AutomatioError`** with the HTTP status and a message that says what fixes it.
- **No double work.** A task start that is repeated after a network failure returns the same task. Search, read and screenshot are repeated only when they were refused before they ran.

## Tools for an agent framework

`agent_tools()` returns the calls as plain functions with types and docstrings: `automatio_run_task`, `automatio_search`, `automatio_read_page`, `automatio_screenshot`. Most frameworks take them as they are or with their own wrapper. The ones below are tested in this repository.

```python
from automatio.tools import agent_tools

tools = agent_tools()  # reads AUTOMATIO_API_KEY
```

| Framework | How it takes them |
|---|---|
| [Pydantic AI](https://ai.pydantic.dev) | `Agent(model, tools=tools)` |
| [Google ADK](https://google.github.io/adk-docs/) | `Agent(name="researcher", model=model, tools=tools)` |
| [Agno](https://docs.agno.com) | `Agent(model=model, tools=tools)` |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | `Agent(name="Researcher", tools=[function_tool(tool) for tool in tools])` |
| [Strands Agents](https://strandsagents.com) | `Agent(tools=[strands.tool(tool) for tool in tools])` |
| [smolagents](https://huggingface.co/docs/smolagents) | `CodeAgent(model=model, tools=[smolagents.tool(tool) for tool in tools])` |
| [CAMEL](https://docs.camel-ai.org) | `ChatAgent(tools=[FunctionTool(tool) for tool in tools])` |
| [AG2](https://ag2.ai) | `Agent("researcher", config=config, tools=tools)` |
| [Microsoft Agent Framework](https://learn.microsoft.com/agent-framework/) | `Agent(client=client, tools=tools)` |

Own packages: [`langchain-automatio`](https://github.com/automatio-co/langchain-automatio), [`automatio-haystack`](https://github.com/automatio-co/automatio-python/tree/main/packages/haystack), [`llama-index-tools-automatio`](https://github.com/automatio-co/automatio-python/tree/main/packages/llama-index).

Calls spend credits of the key's owner; prices are in the [API documentation](https://automatio.ai/api-docs). MIT licence. Questions: support@automatio.ai
