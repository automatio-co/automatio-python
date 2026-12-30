# Automatio for Haystack

[Haystack](https://haystack.deepset.ai) components for [Automatio](https://automatio.ai): give a task to an agent, search the web, read pages.

```bash
pip install automatio-haystack
```

Create an API key at [automatio.ai/integrations](https://automatio.ai/integrations?tab=api-keys) and set it as `AUTOMATIO_API_KEY`. For `AutomatioTask`, switch on agent runs for the key.

```python
from haystack import Pipeline
from haystack_integrations.components.fetchers.automatio import AutomatioFetcher
from haystack_integrations.components.websearch.automatio import AutomatioWebSearch

pipeline = Pipeline()
pipeline.add_component("search", AutomatioWebSearch(top_k=3))
pipeline.add_component("read", AutomatioFetcher(raise_on_failure=False))
pipeline.connect("search.links", "read.urls")

result = pipeline.run({"search": {"query": "How does a heat pump work?"}})
for document in result["read"]["documents"]:
    print(document.meta["url"], len(document.content))
```

| Component | Input | Output |
|---|---|---|
| `AutomatioTask` | `goal` | `result`, `status`, `task_id` |
| `AutomatioWebSearch` | `query` | `documents` with a short preview of each page, `links` |
| `AutomatioFetcher` | `urls` | `documents` with the main content as Markdown |

All three have `run_async`. Each works as a tool of a Haystack `Agent` through `ComponentTool`:

```python
from haystack.tools import ComponentTool
from haystack_integrations.components.connectors.automatio import AutomatioTask

research = ComponentTool(
    component=AutomatioTask(), name="research", description="Give a research task to a separate agent."
)
```

A task can take several minutes. `AutomatioTask(max_wait=120)` stops waiting after two minutes; the task keeps running and comes back with the status `running` and its id.

Calls spend credits of the key's owner; prices are in the [API documentation](https://automatio.ai/api-docs). MIT licence. Questions: support@automatio.ai
