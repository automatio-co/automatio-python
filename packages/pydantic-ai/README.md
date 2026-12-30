# Automatio tools for Pydantic AI

Tools for [Pydantic AI](https://pydantic.dev/docs/ai/) that call [Automatio](https://automatio.ai): give a task to a separate agent, search the web, read a page, take a screenshot.

```bash
pip install pydantic-ai-automatio
```

Create an API key at [automatio.ai/integrations](https://automatio.ai/integrations?tab=api-keys) and set it as `AUTOMATIO_API_KEY`. For `automatio_run_task`, switch on agent runs for the key.

```python
from pydantic_ai import Agent
from pydantic_ai_automatio import AutomatioToolset

agent = Agent("openai:gpt-5-mini", toolsets=[AutomatioToolset()])
print(agent.run_sync("Which three heat pump makers led the German market in 2025? Name your sources.").output)
```

| Tool | What it does |
|---|---|
| `automatio_run_task` | Gives a goal to a separate agent, which searches and reads in its own context. Returns `id`, `status`, `result` and `credits_spent` |
| `automatio_search` | Searches the web. Returns the title, address, description and date of each page |
| `automatio_read_page` | Reads one page. Returns its title and main content as Markdown |
| `automatio_screenshot` | Takes a picture of a page. Returns a link and when it stops working |

A task can take several minutes. `AutomatioToolset(max_wait=120)` stops waiting after two minutes; the task keeps running and comes back with the status `running` and its id. A refused call returns an `error` text that says what fixes it.

Calls spend credits of the key's owner; prices are in the [API documentation](https://automatio.ai/api-docs). MIT licence. Not made by the makers of Pydantic AI. Questions: support@automatio.ai
