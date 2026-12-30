from typing import Any

from haystack import component, default_from_dict, default_to_dict
from haystack.utils import Secret, deserialize_secrets_inplace

from automatio import AsyncAutomatio, Automatio


@component
class AutomatioTask:
    """Gives a goal to an Automatio agent and waits for its written result.

    The agent searches the web, opens pages and reads them on its own. A task can take several minutes.

    ```python
    from haystack_integrations.components.connectors.automatio import AutomatioTask

    task = AutomatioTask()
    print(task.run(goal="Which three heat pump makers led the German market in 2025?")["result"])
    ```
    """

    def __init__(
        self,
        api_key: Secret = Secret.from_env_var("AUTOMATIO_API_KEY"),  # noqa: B008
        max_wait: float = 600.0,
    ) -> None:
        """
        :param api_key: An Automatio API key that may run tasks.
        :param max_wait: Seconds to wait. After that the task comes back with the status "running" and goes on.
        """
        self.api_key = api_key
        self.max_wait = max_wait

    def to_dict(self) -> dict[str, Any]:
        """Serializes the component. The key itself is never part of it."""
        return default_to_dict(self, api_key=self.api_key.to_dict(), max_wait=self.max_wait)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AutomatioTask":
        """Deserializes the component."""
        deserialize_secrets_inplace(data["init_parameters"], keys=["api_key"])
        return default_from_dict(cls, data)

    @component.output_types(result=str, status=str, task_id=str)
    def run(self, goal: str) -> dict[str, str]:
        """
        :param goal: What the agent should do, with every fact it needs.
        :returns: `result` (empty while there is none), `status` and `task_id`.
        """
        task = Automatio(self.api_key.resolve_value()).run_task(goal, max_wait=self.max_wait)
        return {"result": task.result or "", "status": task.status, "task_id": task.id}

    @component.output_types(result=str, status=str, task_id=str)
    async def run_async(self, goal: str) -> dict[str, str]:
        """The same as `run`, without blocking the event loop."""
        task = await AsyncAutomatio(self.api_key.resolve_value()).run_task(goal, max_wait=self.max_wait)
        return {"result": task.result or "", "status": task.status, "task_id": task.id}
