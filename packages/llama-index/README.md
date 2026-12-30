# Automatio tools for LlamaIndex

A [LlamaIndex](https://developers.llamaindex.ai) tool spec for [Automatio](https://automatio.ai): give a task to a separate agent, search the web, read a page, take a screenshot.

```bash
pip install llama-index-tools-automatio
```

Create an API key at [automatio.ai/integrations](https://automatio.ai/integrations?tab=api-keys) and set it as `AUTOMATIO_API_KEY`. For `run_task`, switch on agent runs for the key.

```python
import asyncio

from llama_index.core.agent.workflow import FunctionAgent
from llama_index.llms.openai import OpenAI  # pip install llama-index-llms-openai
from llama_index.tools.automatio import AutomatioToolSpec

agent = FunctionAgent(tools=AutomatioToolSpec().to_tool_list(), llm=OpenAI(model="gpt-5-mini"))


async def main():
    print(await agent.run("Which three heat pump makers led the German market in 2025? Name your sources."))


asyncio.run(main())
```

| Tool | What it does |
|---|---|
| `run_task` | Gives a goal to a separate agent, which searches and reads in its own context. Returns `task_id`, `status`, `result` |
| `search` | Searches the web. Returns a document with a short preview for each page |
| `read_page` | Reads one page. Returns a document with its main content as Markdown |
| `screenshot` | Takes a picture of a page. Returns a link and when it stops working |

A task can take several minutes. `AutomatioToolSpec(max_wait=120)` stops waiting after two minutes; the task keeps running and comes back with the status `running` and its id.

Calls spend credits of the key's owner; prices are in the [API documentation](https://automatio.ai/api-docs). MIT licence. Not made by the makers of LlamaIndex. Questions: support@automatio.ai
