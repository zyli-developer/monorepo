from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from agent_forge.src.models import AgentInstance, AgentStatus
from agent_forge.src.lifecycle import AgentLifecycle
from agent_forge.src.template_registry import TemplateRegistry


class InstanceManager:
    def __init__(self, registry: TemplateRegistry, data_dir: Path | None = None):
        self._registry = registry
        self._data_dir = data_dir
        self._instances: dict[str, AgentInstance] = {}
        self._lifecycles: dict[str, AgentLifecycle] = {}

    def spawn(
        self, template_id: str, agent_name: str, rooms: list[str] | None = None
    ) -> AgentInstance:
        if agent_name in self._instances:
            raise ValueError(f"Agent '{agent_name}' already exists")
        template = self._registry.get(template_id)
        now = datetime.now(timezone.utc).isoformat()
        instance = AgentInstance(
            agent_name=agent_name,
            template_id=template_id,
            status=AgentStatus.ACTIVE,
            rooms=rooms or [],
            config=dict(template.config),
            limits={"max_concurrent": 3, "api_budget_daily": 500},
            lifecycle={
                "auto_start": True,
                "idle_timeout": "1h",
                "auto_wake_on_mention": True,
            },
            created_at=now,
            last_active_at=now,
        )
        lc = AgentLifecycle()
        lc.spawn()
        self._instances[agent_name] = instance
        self._lifecycles[agent_name] = lc
        return instance

    def destroy(self, agent_name: str) -> None:
        inst = self._get_or_raise(agent_name)
        self._lifecycles[agent_name].destroy()
        inst.status = AgentStatus.DESTROYED

    def sleep(self, agent_name: str) -> None:
        inst = self._get_or_raise(agent_name)
        self._lifecycles[agent_name].sleep()
        inst.status = AgentStatus.SLEEPING

    def wake(self, agent_name: str) -> None:
        inst = self._get_or_raise(agent_name)
        self._lifecycles[agent_name].wake()
        inst.status = AgentStatus.ACTIVE
        inst.last_active_at = datetime.now(timezone.utc).isoformat()

    def get(self, agent_name: str) -> AgentInstance:
        return self._get_or_raise(agent_name)

    def list(self, status: AgentStatus | None = None) -> list[AgentInstance]:
        instances = list(self._instances.values())
        if status is not None:
            instances = [i for i in instances if i.status == status]
        return instances

    def _get_or_raise(self, agent_name: str) -> AgentInstance:
        if agent_name not in self._instances:
            raise KeyError(f"Agent '{agent_name}' not found")
        return self._instances[agent_name]
