# Automatio for Python

Packages for the [Automatio](https://automatio.ai) API: give an AI agent a task, search the web, read a page, take a screenshot.

| Package | For |
|---|---|
| [`automatio`](packages/automatio) | The client, and plain functions for Pydantic AI, Google ADK, Agno, OpenAI Agents SDK, Strands Agents, smolagents, CAMEL, AG2 and Microsoft Agent Framework |
| [`automatio-haystack`](packages/haystack) | Haystack |
| [`llama-index-tools-automatio`](packages/llama-index) | LlamaIndex |
| [`langchain-automatio`](https://github.com/automatio-co/langchain-automatio) | LangChain, in its own repository |

Each folder has its own tests: `pip install -e packages/automatio pytest && pytest packages/automatio`. `frameworks/` checks the plain functions inside each framework.
