# Automatio tools for CrewAI

Tools for [CrewAI](https://docs.crewai.com) that call [Automatio](https://automatio.ai): give a task to a separate agent, search the web, read a page, take a screenshot.

```bash
pip install crewai-automatio
```

Create an API key at [automatio.ai/integrations](https://automatio.ai/integrations?tab=api-keys) and set it as `AUTOMATIO_API_KEY`. For `automatio_run_task`, switch on agent runs for the key.

```python
from crewai import Agent, Crew, Task
from crewai_automatio import automatio_tools

researcher = Agent(
    role="Market researcher",
    goal="Answer with figures and their sources",
    backstory="You check every figure on the page it comes from.",
    tools=automatio_tools(),
)
question = Task(
    description="Which three heat pump makers led the German market in 2025?",
    expected_output="Three names, a figure for each, and the address of every source",
    agent=researcher,
)
print(Crew(agents=[researcher], tasks=[question]).kickoff())
```

| Tool | What it does |
|---|---|
| `automatio_run_task` | Gives a goal to a separate agent, which searches and reads in its own context. Returns `id`, `status`, `result` and `credits_spent` |
| `automatio_search` | Searches the web. Returns the title, address, description and date of each page |
| `automatio_read_page` | Reads one page. Returns its title and main content as Markdown |
| `automatio_screenshot` | Takes a picture of a page. Returns a link and when it stops working |

A task can take several minutes. `automatio_tools(max_wait=120)` stops waiting after two minutes; the task keeps running and comes back with the status `running` and its id. A refused call returns an `error` text that says what fixes it.

Calls spend credits of the key's owner; prices are in the [API documentation](https://automatio.ai/api-docs). MIT licence. Not made by CrewAI. Questions: support@automatio.ai
