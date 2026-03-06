# AgentForge + Socialware Creator Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement AgentForge full functionality (template registry, lifecycle, resource control, adapters, hooks, cooperation) + two Claude Code skills (/socialware-creator, /agentforge) + docs/agentforge/ technical documentation.

**Architecture:** AgentForge is a Python Socialware package under `ezagent/socialware/agent-forge/`. It defines an AgentAdapter Protocol, manages Agent lifecycle via a state machine, and integrates with the Engine Hook Pipeline. Two Claude Code skills provide developer-facing automation. Simulation mode (方案 B) uses Markdown room files for pre-runtime interaction.

**Tech Stack:** Python 3.10+ (dataclasses, Protocol, AsyncIterator), toml (config), pytest (testing), Claude Code skills (Markdown)

---

## Phase 1: Core Data Models + Adapter Protocol (Foundation)

### Task 1: AgentForge package scaffold + manifest.toml

**Files:**
- Create: `ezagent/socialware/agent-forge/manifest.toml`
- Create: `ezagent/socialware/agent-forge/src/__init__.py`
- Create: `ezagent/socialware/agent-forge/src/models.py`
- Test: `ezagent/socialware/agent-forge/tests/__init__.py`
- Test: `ezagent/socialware/agent-forge/tests/test_models.py`

**Step 1: Create directory structure**

```bash
mkdir -p ezagent/socialware/agent-forge/{src/adapters,templates,agents,hooks,tests}
touch ezagent/socialware/agent-forge/src/__init__.py
touch ezagent/socialware/agent-forge/src/adapters/__init__.py
touch ezagent/socialware/agent-forge/tests/__init__.py
```

**Step 2: Write manifest.toml**

```toml
[socialware]
id = "agent-forge"
name = "AgentForge"
namespace = "af"
version = "0.9.3"

[declaration]
content_types = ["af:template.register", "af:instance.spawn", "af:instance.destroy",
                 "af:instance.wake", "af:instance.sleep", "af:instance.configure",
                 "af:instance.join", "af:instance.leave",
                 "af:role.grant", "af:role.revoke"]
hooks = ["check_role", "on_command", "on_mention", "auto_wake", "idle_check", "resource_guard"]
roles = ["af:admin", "af:operator", "af:agent"]
flows = ["agent_lifecycle"]

[commands]
spawn = { params = ["template", "name", "rooms?"], role = "af:operator" }
destroy = { params = ["name"], role = "af:operator" }
list = { params = ["status?"], role = "af:operator" }
wake = { params = ["name"], role = "af:operator" }
sleep = { params = ["name"], role = "af:operator" }
config = { params = ["name", "key", "value"], role = "af:admin" }
templates = { params = [], role = "af:operator" }
register-template = { params = ["id", "adapter", "config"], role = "af:admin" }

[dependencies]
extensions = ["EXT-04", "EXT-06", "EXT-13", "EXT-15", "EXT-17"]
socialware = ["event-weaver"]

[policy]
max_agents = 50
max_concurrent_per_agent = 3
default_idle_timeout = "1h"
```

**Step 3: Write failing test for data models**

```python
# tests/test_models.py
from agent_forge.src.models import (
    AgentStatus, AgentTemplate, AgentInstance,
    AgentMessage, AgentContext, AgentChunk, AgentCapabilities,
)

def test_agent_status_enum():
    assert AgentStatus.CREATED.value == "created"
    assert AgentStatus.ACTIVE.value == "active"
    assert AgentStatus.SLEEPING.value == "sleeping"
    assert AgentStatus.DESTROYED.value == "destroyed"

def test_agent_template_creation():
    t = AgentTemplate(
        id="code-reviewer",
        name="Code Reviewer",
        adapter="claude-code",
        config={"model": "sonnet", "allowed_tools": ["Read", "Search"]},
        default_role="af:agent",
        soul_template="# Review Bot\nYou are a code reviewer.",
        description="Reviews code for quality and security.",
    )
    assert t.id == "code-reviewer"
    assert t.adapter == "claude-code"

def test_agent_instance_creation():
    inst = AgentInstance(
        agent_name="review-bot",
        template_id="code-reviewer",
        status=AgentStatus.CREATED,
        rooms=[],
        config={"model": "sonnet"},
        limits={"max_concurrent": 3, "api_budget_daily": 500},
        lifecycle={"auto_start": True, "idle_timeout": "1h", "auto_wake_on_mention": True},
    )
    assert inst.status == AgentStatus.CREATED
    assert inst.limits["max_concurrent"] == 3

def test_agent_message():
    msg = AgentMessage(
        content="check PR #501",
        author="@alice:relay-a.example.com",
        room_id="room-123",
        ref_id="ref-456",
    )
    assert msg.author.startswith("@alice")

def test_agent_chunk_types():
    text_chunk = AgentChunk(type="text", content="Hello")
    done_chunk = AgentChunk(type="done", content=None)
    assert text_chunk.type == "text"
    assert done_chunk.type == "done"
```

**Step 4: Run test to verify it fails**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'agent_forge'`

**Step 5: Write data models**

```python
# src/models.py
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class AgentStatus(Enum):
    CREATED = "created"
    ACTIVE = "active"
    SLEEPING = "sleeping"
    DESTROYED = "destroyed"


@dataclass
class AgentTemplate:
    id: str
    name: str
    adapter: str
    config: dict[str, Any]
    default_role: str
    soul_template: str
    description: str


@dataclass
class AgentInstance:
    agent_name: str
    template_id: str
    status: AgentStatus
    rooms: list[str] = field(default_factory=list)
    config: dict[str, Any] = field(default_factory=dict)
    limits: dict[str, Any] = field(default_factory=dict)
    lifecycle: dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None
    last_active_at: Optional[str] = None


@dataclass
class AgentMessage:
    content: str
    author: str
    room_id: str
    ref_id: str
    command: Optional[dict[str, Any]] = None


@dataclass
class ContextMessage:
    content: str
    author: str
    ref_id: str
    timestamp: str


@dataclass
class AgentContext:
    segment: list[ContextMessage] = field(default_factory=list)
    room_members: list[dict[str, Any]] = field(default_factory=list)
    working_dir: Optional[str] = None
    system_prompt: str = ""
    max_tokens: int = 4096


@dataclass
class AgentChunk:
    type: str  # "text" | "tool_use" | "tool_result" | "done" | "error"
    content: Any = None


@dataclass
class AgentCapabilities:
    streaming: bool = True
    tool_use: bool = False
    max_context_tokens: int = 8000
```

**Step 6: Run test to verify it passes**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_models.py -v`
Expected: PASS (5 tests)

**Step 7: Commit**

```bash
git add ezagent/socialware/agent-forge/
git commit -m "feat(ezagent): scaffold AgentForge package with data models and manifest"
```

---

### Task 2: AgentAdapter Protocol + BaseAdapter

**Files:**
- Create: `ezagent/socialware/agent-forge/src/adapters/protocol.py`
- Create: `ezagent/socialware/agent-forge/src/adapters/base.py`
- Test: `ezagent/socialware/agent-forge/tests/test_adapters.py`

**Step 1: Write failing test**

```python
# tests/test_adapters.py
import asyncio
from agent_forge.src.adapters.protocol import AgentAdapter
from agent_forge.src.adapters.base import BaseAdapter
from agent_forge.src.models import (
    AgentMessage, AgentContext, AgentChunk, AgentCapabilities,
)


def test_base_adapter_is_agent_adapter():
    """BaseAdapter must implement AgentAdapter protocol."""
    assert issubclass(BaseAdapter, AgentAdapter) or hasattr(BaseAdapter, "handle_message")


class EchoAdapter(BaseAdapter):
    """Test adapter that echoes input."""
    async def _generate(self, message: AgentMessage, context: AgentContext):
        yield AgentChunk(type="text", content=f"Echo: {message.content}")
        yield AgentChunk(type="done", content=None)

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities(streaming=True, tool_use=False)


def test_echo_adapter_handle_message():
    adapter = EchoAdapter(config={})
    msg = AgentMessage(content="hello", author="@alice:r", room_id="r1", ref_id="ref1")
    ctx = AgentContext(system_prompt="You are a test bot.")

    chunks = []
    async def collect():
        async for chunk in adapter.handle_message(msg, ctx):
            chunks.append(chunk)

    asyncio.run(collect())
    assert len(chunks) == 2
    assert chunks[0].type == "text"
    assert chunks[0].content == "Echo: hello"
    assert chunks[1].type == "done"


def test_adapter_capabilities():
    adapter = EchoAdapter(config={})
    caps = adapter.capabilities()
    assert caps.streaming is True
    assert caps.tool_use is False
```

**Step 2: Run test to verify it fails**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_adapters.py -v`
Expected: FAIL

**Step 3: Write protocol and base adapter**

```python
# src/adapters/protocol.py
from __future__ import annotations
from typing import Any, AsyncIterator, Protocol, runtime_checkable
from agent_forge.src.models import AgentMessage, AgentContext, AgentChunk, AgentCapabilities


@runtime_checkable
class AgentAdapter(Protocol):
    async def handle_message(
        self, message: AgentMessage, context: AgentContext
    ) -> AsyncIterator[AgentChunk]: ...

    async def handle_tool_result(
        self, tool_use_id: str, result: Any
    ) -> AsyncIterator[AgentChunk]: ...

    def capabilities(self) -> AgentCapabilities: ...
```

```python
# src/adapters/base.py
from __future__ import annotations
from typing import Any, AsyncIterator
from agent_forge.src.models import (
    AgentMessage, AgentContext, AgentChunk, AgentCapabilities,
)


class BaseAdapter:
    def __init__(self, config: dict[str, Any]):
        self.config = config

    async def handle_message(
        self, message: AgentMessage, context: AgentContext
    ) -> AsyncIterator[AgentChunk]:
        async for chunk in self._generate(message, context):
            yield chunk

    async def _generate(
        self, message: AgentMessage, context: AgentContext
    ) -> AsyncIterator[AgentChunk]:
        raise NotImplementedError

    async def handle_tool_result(
        self, tool_use_id: str, result: Any
    ) -> AsyncIterator[AgentChunk]:
        yield AgentChunk(type="error", content="Tool use not supported by this adapter")

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities()
```

**Step 4: Run test to verify it passes**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_adapters.py -v`
Expected: PASS (3 tests)

**Step 5: Commit**

```bash
git add ezagent/socialware/agent-forge/src/adapters/ ezagent/socialware/agent-forge/tests/test_adapters.py
git commit -m "feat(ezagent): add AgentAdapter Protocol and BaseAdapter"
```

---

### Task 3: Template Registry

**Files:**
- Create: `ezagent/socialware/agent-forge/src/template_registry.py`
- Create: `ezagent/socialware/agent-forge/templates/code-reviewer.toml`
- Test: `ezagent/socialware/agent-forge/tests/test_template_registry.py`

**Step 1: Write failing test**

```python
# tests/test_template_registry.py
import pytest
from pathlib import Path
from agent_forge.src.template_registry import TemplateRegistry
from agent_forge.src.models import AgentTemplate


@pytest.fixture
def registry(tmp_path):
    return TemplateRegistry(templates_dir=tmp_path)


def test_register_and_get(registry):
    t = AgentTemplate(
        id="code-reviewer", name="Code Reviewer", adapter="claude-code",
        config={"model": "sonnet"}, default_role="af:agent",
        soul_template="You review code.", description="Code reviewer agent",
    )
    registry.register(t)
    got = registry.get("code-reviewer")
    assert got.id == "code-reviewer"
    assert got.adapter == "claude-code"


def test_get_nonexistent(registry):
    with pytest.raises(KeyError, match="Template 'nonexistent' not found"):
        registry.get("nonexistent")


def test_list_templates(registry):
    t1 = AgentTemplate(id="a", name="A", adapter="x", config={},
                        default_role="af:agent", soul_template="", description="")
    t2 = AgentTemplate(id="b", name="B", adapter="y", config={},
                        default_role="af:agent", soul_template="", description="")
    registry.register(t1)
    registry.register(t2)
    templates = registry.list()
    assert len(templates) == 2
    ids = {t.id for t in templates}
    assert ids == {"a", "b"}


def test_unregister(registry):
    t = AgentTemplate(id="x", name="X", adapter="z", config={},
                       default_role="af:agent", soul_template="", description="")
    registry.register(t)
    registry.unregister("x")
    with pytest.raises(KeyError):
        registry.get("x")


def test_load_from_toml(tmp_path):
    toml_content = '''
id = "code-reviewer"
name = "Code Reviewer"
adapter = "claude-code"
default_role = "af:agent"
soul_template = "You are a code reviewer."
description = "Reviews code."

[config]
model = "sonnet"
allowed_tools = ["Read", "Search"]
max_tokens = 4096
'''
    (tmp_path / "code-reviewer.toml").write_text(toml_content)
    registry = TemplateRegistry(templates_dir=tmp_path)
    registry.load_from_dir()
    t = registry.get("code-reviewer")
    assert t.adapter == "claude-code"
    assert t.config["model"] == "sonnet"


def test_duplicate_register_raises(registry):
    t = AgentTemplate(id="dup", name="Dup", adapter="x", config={},
                       default_role="af:agent", soul_template="", description="")
    registry.register(t)
    with pytest.raises(ValueError, match="already registered"):
        registry.register(t)
```

**Step 2: Run test to verify it fails**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_template_registry.py -v`
Expected: FAIL

**Step 3: Write template_registry.py**

```python
# src/template_registry.py
from __future__ import annotations
from pathlib import Path
from agent_forge.src.models import AgentTemplate

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib


class TemplateRegistry:
    def __init__(self, templates_dir: Path | None = None):
        self._templates: dict[str, AgentTemplate] = {}
        self._templates_dir = templates_dir

    def register(self, template: AgentTemplate) -> None:
        if template.id in self._templates:
            raise ValueError(f"Template '{template.id}' already registered")
        self._templates[template.id] = template

    def unregister(self, template_id: str) -> None:
        if template_id not in self._templates:
            raise KeyError(f"Template '{template_id}' not found")
        del self._templates[template_id]

    def get(self, template_id: str) -> AgentTemplate:
        if template_id not in self._templates:
            raise KeyError(f"Template '{template_id}' not found")
        return self._templates[template_id]

    def list(self) -> list[AgentTemplate]:
        return list(self._templates.values())

    def load_from_dir(self) -> None:
        if self._templates_dir is None:
            return
        for path in self._templates_dir.glob("*.toml"):
            with open(path, "rb") as f:
                data = tomllib.load(f)
            template = AgentTemplate(
                id=data["id"],
                name=data["name"],
                adapter=data["adapter"],
                config=data.get("config", {}),
                default_role=data.get("default_role", "af:agent"),
                soul_template=data.get("soul_template", ""),
                description=data.get("description", ""),
            )
            self._templates[template.id] = template
```

**Step 4: Write preset template file**

```toml
# templates/code-reviewer.toml
id = "code-reviewer"
name = "Code Reviewer"
adapter = "claude-code"
default_role = "af:agent"
soul_template = """# Code Reviewer

You are a code reviewer working in the ezagent collaborative platform.

## Behavior Guidelines
- Focus on code quality, security vulnerabilities, and best practices
- Be concise and actionable in your feedback
- If unsure, ask for clarification rather than guessing
"""
description = "Automated code review agent for PR quality and security checks."

[config]
model = "sonnet"
allowed_tools = ["Read", "Search", "Bash(read-only)"]
max_tokens = 4096
```

**Step 5: Run tests**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_template_registry.py -v`
Expected: PASS (6 tests)

**Step 6: Commit**

```bash
git add ezagent/socialware/agent-forge/src/template_registry.py ezagent/socialware/agent-forge/templates/ ezagent/socialware/agent-forge/tests/test_template_registry.py
git commit -m "feat(ezagent): add TemplateRegistry with TOML loading"
```

---

### Task 4: Lifecycle State Machine

**Files:**
- Create: `ezagent/socialware/agent-forge/src/lifecycle.py`
- Test: `ezagent/socialware/agent-forge/tests/test_lifecycle.py`

**Step 1: Write failing test**

```python
# tests/test_lifecycle.py
import pytest
from agent_forge.src.lifecycle import AgentLifecycle, InvalidTransition
from agent_forge.src.models import AgentStatus


def test_initial_state():
    lc = AgentLifecycle()
    assert lc.state == AgentStatus.CREATED


def test_spawn_transition():
    lc = AgentLifecycle()
    lc.spawn()
    assert lc.state == AgentStatus.ACTIVE


def test_sleep_transition():
    lc = AgentLifecycle()
    lc.spawn()
    lc.sleep()
    assert lc.state == AgentStatus.SLEEPING


def test_wake_transition():
    lc = AgentLifecycle()
    lc.spawn()
    lc.sleep()
    lc.wake()
    assert lc.state == AgentStatus.ACTIVE


def test_destroy_from_active():
    lc = AgentLifecycle()
    lc.spawn()
    lc.destroy()
    assert lc.state == AgentStatus.DESTROYED


def test_destroy_from_sleeping():
    lc = AgentLifecycle()
    lc.spawn()
    lc.sleep()
    lc.destroy()
    assert lc.state == AgentStatus.DESTROYED


def test_invalid_sleep_from_created():
    lc = AgentLifecycle()
    with pytest.raises(InvalidTransition):
        lc.sleep()


def test_invalid_spawn_from_active():
    lc = AgentLifecycle()
    lc.spawn()
    with pytest.raises(InvalidTransition):
        lc.spawn()


def test_invalid_transition_from_destroyed():
    lc = AgentLifecycle()
    lc.spawn()
    lc.destroy()
    with pytest.raises(InvalidTransition):
        lc.wake()


def test_transition_history():
    lc = AgentLifecycle()
    lc.spawn()
    lc.sleep()
    lc.wake()
    assert lc.history == [
        (AgentStatus.CREATED, AgentStatus.ACTIVE),
        (AgentStatus.ACTIVE, AgentStatus.SLEEPING),
        (AgentStatus.SLEEPING, AgentStatus.ACTIVE),
    ]
```

**Step 2: Run test to verify it fails**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_lifecycle.py -v`
Expected: FAIL

**Step 3: Write lifecycle.py**

```python
# src/lifecycle.py
from __future__ import annotations
from agent_forge.src.models import AgentStatus


class InvalidTransition(Exception):
    pass


# Valid transitions: (from_state, action) -> to_state
_TRANSITIONS: dict[tuple[AgentStatus, str], AgentStatus] = {
    (AgentStatus.CREATED, "spawn"): AgentStatus.ACTIVE,
    (AgentStatus.ACTIVE, "sleep"): AgentStatus.SLEEPING,
    (AgentStatus.SLEEPING, "wake"): AgentStatus.ACTIVE,
    (AgentStatus.ACTIVE, "destroy"): AgentStatus.DESTROYED,
    (AgentStatus.SLEEPING, "destroy"): AgentStatus.DESTROYED,
}


class AgentLifecycle:
    def __init__(self, initial: AgentStatus = AgentStatus.CREATED):
        self._state = initial
        self._history: list[tuple[AgentStatus, AgentStatus]] = []

    @property
    def state(self) -> AgentStatus:
        return self._state

    @property
    def history(self) -> list[tuple[AgentStatus, AgentStatus]]:
        return list(self._history)

    def _transition(self, action: str) -> None:
        key = (self._state, action)
        if key not in _TRANSITIONS:
            raise InvalidTransition(
                f"Cannot '{action}' from state {self._state.value}"
            )
        old = self._state
        self._state = _TRANSITIONS[key]
        self._history.append((old, self._state))

    def spawn(self) -> None:
        self._transition("spawn")

    def sleep(self) -> None:
        self._transition("sleep")

    def wake(self) -> None:
        self._transition("wake")

    def destroy(self) -> None:
        self._transition("destroy")
```

**Step 4: Run tests**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_lifecycle.py -v`
Expected: PASS (10 tests)

**Step 5: Commit**

```bash
git add ezagent/socialware/agent-forge/src/lifecycle.py ezagent/socialware/agent-forge/tests/test_lifecycle.py
git commit -m "feat(ezagent): add AgentLifecycle state machine"
```

---

### Task 5: Instance Manager

**Files:**
- Create: `ezagent/socialware/agent-forge/src/instance_manager.py`
- Test: `ezagent/socialware/agent-forge/tests/test_instance_manager.py`

**Step 1: Write failing test**

```python
# tests/test_instance_manager.py
import pytest
from agent_forge.src.instance_manager import InstanceManager
from agent_forge.src.template_registry import TemplateRegistry
from agent_forge.src.models import AgentStatus, AgentTemplate


@pytest.fixture
def setup(tmp_path):
    registry = TemplateRegistry(templates_dir=tmp_path)
    registry.register(AgentTemplate(
        id="test-tmpl", name="Test", adapter="echo",
        config={"model": "test"}, default_role="af:agent",
        soul_template="test", description="test template",
    ))
    manager = InstanceManager(registry=registry, data_dir=tmp_path / "agents")
    return manager, registry


def test_spawn_creates_instance(setup):
    mgr, _ = setup
    inst = mgr.spawn(template_id="test-tmpl", agent_name="bot-1", rooms=["room-a"])
    assert inst.agent_name == "bot-1"
    assert inst.template_id == "test-tmpl"
    assert inst.status == AgentStatus.ACTIVE
    assert "room-a" in inst.rooms


def test_spawn_duplicate_raises(setup):
    mgr, _ = setup
    mgr.spawn(template_id="test-tmpl", agent_name="bot-1")
    with pytest.raises(ValueError, match="already exists"):
        mgr.spawn(template_id="test-tmpl", agent_name="bot-1")


def test_spawn_invalid_template_raises(setup):
    mgr, _ = setup
    with pytest.raises(KeyError, match="not found"):
        mgr.spawn(template_id="nonexistent", agent_name="bot-x")


def test_destroy_instance(setup):
    mgr, _ = setup
    mgr.spawn(template_id="test-tmpl", agent_name="bot-1")
    mgr.destroy("bot-1")
    inst = mgr.get("bot-1")
    assert inst.status == AgentStatus.DESTROYED


def test_list_instances(setup):
    mgr, _ = setup
    mgr.spawn(template_id="test-tmpl", agent_name="bot-1")
    mgr.spawn(template_id="test-tmpl", agent_name="bot-2")
    all_inst = mgr.list()
    assert len(all_inst) == 2


def test_list_by_status(setup):
    mgr, _ = setup
    mgr.spawn(template_id="test-tmpl", agent_name="bot-1")
    mgr.spawn(template_id="test-tmpl", agent_name="bot-2")
    mgr.sleep("bot-2")
    active = mgr.list(status=AgentStatus.ACTIVE)
    assert len(active) == 1
    assert active[0].agent_name == "bot-1"


def test_sleep_and_wake(setup):
    mgr, _ = setup
    mgr.spawn(template_id="test-tmpl", agent_name="bot-1")
    mgr.sleep("bot-1")
    assert mgr.get("bot-1").status == AgentStatus.SLEEPING
    mgr.wake("bot-1")
    assert mgr.get("bot-1").status == AgentStatus.ACTIVE


def test_get_nonexistent_raises(setup):
    mgr, _ = setup
    with pytest.raises(KeyError, match="not found"):
        mgr.get("ghost")
```

**Step 2: Run test to verify it fails**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_instance_manager.py -v`
Expected: FAIL

**Step 3: Write instance_manager.py**

```python
# src/instance_manager.py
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
```

**Step 4: Run tests**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_instance_manager.py -v`
Expected: PASS (8 tests)

**Step 5: Commit**

```bash
git add ezagent/socialware/agent-forge/src/instance_manager.py ezagent/socialware/agent-forge/tests/test_instance_manager.py
git commit -m "feat(ezagent): add InstanceManager with spawn/destroy/sleep/wake"
```

---

## Phase 2: Resource Control + Context Builder + Cooperation

### Task 6: Resource Guard

**Files:**
- Create: `ezagent/socialware/agent-forge/src/resource_guard.py`
- Test: `ezagent/socialware/agent-forge/tests/test_resource_guard.py`

**Step 1: Write failing test**

```python
# tests/test_resource_guard.py
import pytest
from agent_forge.src.resource_guard import ResourceGuard


@pytest.fixture
def guard():
    return ResourceGuard(
        max_agents=3,
        max_concurrent_per_agent=2,
        default_idle_timeout="1h",
    )


def test_check_agent_limit_ok(guard):
    guard.check_agent_limit(current_count=2)  # no exception


def test_check_agent_limit_exceeded(guard):
    with pytest.raises(ResourceGuard.LimitExceeded, match="MAX_AGENTS_REACHED"):
        guard.check_agent_limit(current_count=3)


def test_check_concurrent_ok(guard):
    guard.check_concurrent("bot-1", current_concurrent=1, max_concurrent=2)


def test_check_concurrent_exceeded(guard):
    with pytest.raises(ResourceGuard.LimitExceeded, match="AGENT_BUSY"):
        guard.check_concurrent("bot-1", current_concurrent=2, max_concurrent=2)


def test_check_budget_ok(guard):
    guard.check_budget("bot-1", used_today=499, daily_limit=500)


def test_check_budget_exceeded(guard):
    with pytest.raises(ResourceGuard.LimitExceeded, match="BUDGET_EXHAUSTED"):
        guard.check_budget("bot-1", used_today=500, daily_limit=500)


def test_check_sandbox_ok(guard):
    allowed = [{"path": "/projects/myapp", "access": "read-write"}]
    guard.check_sandbox("/projects/myapp/src/main.py", allowed)


def test_check_sandbox_violation(guard):
    allowed = [{"path": "/projects/myapp", "access": "read-only"}]
    with pytest.raises(ResourceGuard.LimitExceeded, match="SANDBOX_VIOLATION"):
        guard.check_sandbox("/etc/passwd", allowed)
```

**Step 2: Run test to verify it fails**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_resource_guard.py -v`
Expected: FAIL

**Step 3: Write resource_guard.py**

```python
# src/resource_guard.py
from __future__ import annotations


class ResourceGuard:
    class LimitExceeded(Exception):
        def __init__(self, code: str, message: str):
            self.code = code
            super().__init__(f"{code}: {message}")

    def __init__(
        self,
        max_agents: int = 50,
        max_concurrent_per_agent: int = 3,
        default_idle_timeout: str = "1h",
    ):
        self.max_agents = max_agents
        self.max_concurrent_per_agent = max_concurrent_per_agent
        self.default_idle_timeout = default_idle_timeout

    def check_agent_limit(self, current_count: int) -> None:
        if current_count >= self.max_agents:
            raise self.LimitExceeded(
                "MAX_AGENTS_REACHED",
                f"Agent limit {self.max_agents} reached",
            )

    def check_concurrent(
        self, agent_name: str, current_concurrent: int, max_concurrent: int
    ) -> None:
        if current_concurrent >= max_concurrent:
            raise self.LimitExceeded(
                "AGENT_BUSY",
                f"Agent '{agent_name}' concurrent limit {max_concurrent} reached",
            )

    def check_budget(
        self, agent_name: str, used_today: int, daily_limit: int
    ) -> None:
        if used_today >= daily_limit:
            raise self.LimitExceeded(
                "BUDGET_EXHAUSTED",
                f"Agent '{agent_name}' daily budget {daily_limit} exhausted",
            )

    def check_sandbox(
        self, target_path: str, allowed_paths: list[dict[str, str]]
    ) -> None:
        for entry in allowed_paths:
            if target_path.startswith(entry["path"]):
                return
        raise self.LimitExceeded(
            "SANDBOX_VIOLATION",
            f"Path '{target_path}' not in allowed sandbox",
        )
```

**Step 4: Run tests**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_resource_guard.py -v`
Expected: PASS (8 tests)

**Step 5: Commit**

```bash
git add ezagent/socialware/agent-forge/src/resource_guard.py ezagent/socialware/agent-forge/tests/test_resource_guard.py
git commit -m "feat(ezagent): add ResourceGuard with limit/budget/sandbox checks"
```

---

### Task 7: Context Builder (Conversation Segment)

**Files:**
- Create: `ezagent/socialware/agent-forge/src/context_builder.py`
- Test: `ezagent/socialware/agent-forge/tests/test_context_builder.py`

**Step 1: Write failing test**

```python
# tests/test_context_builder.py
import pytest
from agent_forge.src.context_builder import ContextBuilder, SegmentConfig
from agent_forge.src.models import ContextMessage


def _msg(ref_id: str, content: str, author: str = "@alice:r",
         thread_id: str | None = None, reply_to: str | None = None,
         channels: list[str] | None = None, timestamp: str = "2026-03-06T10:00:00Z"):
    return {
        "ref_id": ref_id, "content": content, "author": author,
        "thread_id": thread_id, "reply_to": reply_to,
        "channels": channels or [], "timestamp": timestamp,
    }


@pytest.fixture
def builder():
    return ContextBuilder(config=SegmentConfig(
        max_context_messages=10,
        max_context_tokens=8000,
        min_context_messages=3,
    ))


def test_thread_is_segment(builder):
    """If trigger is in a thread, the thread IS the segment."""
    history = [
        _msg("r1", "Thread root", thread_id=None),
        _msg("r2", "Reply 1", thread_id="r1"),
        _msg("r3", "Reply 2", thread_id="r1"),
        _msg("r4", "@bot help", thread_id="r1"),
        _msg("r5", "Unrelated msg"),
    ]
    trigger = _msg("r4", "@bot help", thread_id="r1")
    segment = builder.build(trigger, history)
    ref_ids = [m.ref_id for m in segment]
    assert ref_ids == ["r1", "r2", "r3", "r4"]
    assert "r5" not in ref_ids


def test_reply_chain(builder):
    """Trace reply_to chain when no thread."""
    history = [
        _msg("r1", "Original question"),
        _msg("r2", "Follow up", reply_to="r1"),
        _msg("r3", "@bot answer this", reply_to="r2"),
        _msg("r4", "Noise"),
    ]
    trigger = _msg("r3", "@bot answer this", reply_to="r2")
    segment = builder.build(trigger, history)
    ref_ids = [m.ref_id for m in segment]
    assert "r1" in ref_ids
    assert "r2" in ref_ids
    assert "r3" in ref_ids


def test_channel_fallback(builder):
    """Fill with same-channel recent messages if segment too short."""
    history = [
        _msg("r1", "msg 1", channels=["code-review"]),
        _msg("r2", "msg 2", channels=["code-review"]),
        _msg("r3", "msg 3", channels=["general"]),
        _msg("r4", "@bot help", channels=["code-review"]),
    ]
    trigger = _msg("r4", "@bot help", channels=["code-review"])
    segment = builder.build(trigger, history)
    ref_ids = [m.ref_id for m in segment]
    assert "r1" in ref_ids
    assert "r2" in ref_ids
    assert "r3" not in ref_ids  # different channel


def test_empty_history(builder):
    trigger = _msg("r1", "@bot help")
    segment = builder.build(trigger, [])
    assert len(segment) == 0
```

**Step 2: Run test to verify it fails**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_context_builder.py -v`
Expected: FAIL

**Step 3: Write context_builder.py**

```python
# src/context_builder.py
from __future__ import annotations
from dataclasses import dataclass
from agent_forge.src.models import ContextMessage


@dataclass
class SegmentConfig:
    max_context_messages: int = 20
    max_context_tokens: int = 8000
    min_context_messages: int = 3


class ContextBuilder:
    def __init__(self, config: SegmentConfig | None = None):
        self.config = config or SegmentConfig()

    def build(
        self, trigger: dict, history: list[dict]
    ) -> list[ContextMessage]:
        # Index history by ref_id
        by_ref = {m["ref_id"]: m for m in history}

        # 1. If in thread, thread is the segment
        if trigger.get("thread_id"):
            thread_id = trigger["thread_id"]
            thread_msgs = [
                m for m in history
                if m["ref_id"] == thread_id or m.get("thread_id") == thread_id
            ]
            return self._to_context(thread_msgs)

        # 2. Trace reply_to chain
        segment_refs: list[dict] = []
        self._trace_reply_chain(trigger, by_ref, segment_refs)

        # 3. If segment too short, fill with same-channel recent messages
        if len(segment_refs) < self.config.min_context_messages:
            channels = trigger.get("channels", [])
            channel = channels[0] if channels else None
            for m in reversed(history):
                if m["ref_id"] in {s["ref_id"] for s in segment_refs}:
                    continue
                if channel is None or channel in m.get("channels", []):
                    segment_refs.insert(0, m)
                if len(segment_refs) >= self.config.max_context_messages:
                    break

        # Deduplicate preserving order
        seen = set()
        deduped = []
        for m in segment_refs:
            if m["ref_id"] not in seen:
                seen.add(m["ref_id"])
                deduped.append(m)

        return self._to_context(deduped[:self.config.max_context_messages])

    def _trace_reply_chain(
        self, msg: dict, by_ref: dict[str, dict], result: list[dict]
    ) -> None:
        chain = []
        current = msg
        while current:
            chain.append(current)
            reply_to = current.get("reply_to")
            current = by_ref.get(reply_to) if reply_to else None
        result.extend(reversed(chain))

    def _to_context(self, messages: list[dict]) -> list[ContextMessage]:
        return [
            ContextMessage(
                content=m["content"],
                author=m["author"],
                ref_id=m["ref_id"],
                timestamp=m.get("timestamp", ""),
            )
            for m in messages
        ]
```

**Step 4: Run tests**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_context_builder.py -v`
Expected: PASS (4 tests)

**Step 5: Commit**

```bash
git add ezagent/socialware/agent-forge/src/context_builder.py ezagent/socialware/agent-forge/tests/test_context_builder.py
git commit -m "feat(ezagent): add ContextBuilder for Conversation Segment"
```

---

### Task 8: Cooperation Engine (Pipeline + Ensemble)

**Files:**
- Create: `ezagent/socialware/agent-forge/src/cooperation.py`
- Test: `ezagent/socialware/agent-forge/tests/test_cooperation.py`

**Step 1: Write failing test**

```python
# tests/test_cooperation.py
import pytest
from agent_forge.src.cooperation import CooperationEngine, PipelineStep


def test_pipeline_definition():
    pipeline = CooperationEngine.pipeline(
        name="code-review-pipeline",
        steps=[
            PipelineStep(role="coder", template="task-worker", trigger="task.assign"),
            PipelineStep(role="reviewer", template="code-reviewer", trigger="task.submit"),
            PipelineStep(role="tester", template="task-worker", trigger="review.approved"),
        ],
    )
    assert pipeline.name == "code-review-pipeline"
    assert len(pipeline.steps) == 3


def test_pipeline_next_step():
    pipeline = CooperationEngine.pipeline(
        name="test",
        steps=[
            PipelineStep(role="a", template="t1", trigger="start"),
            PipelineStep(role="b", template="t2", trigger="a.done"),
        ],
    )
    step = pipeline.next_step("a.done")
    assert step is not None
    assert step.role == "b"


def test_pipeline_no_next():
    pipeline = CooperationEngine.pipeline(
        name="test",
        steps=[
            PipelineStep(role="a", template="t1", trigger="start"),
        ],
    )
    step = pipeline.next_step("a.done")
    assert step is None


def test_ensemble_definition():
    ensemble = CooperationEngine.ensemble(
        name="review-ensemble",
        agents=["reviewer-1", "reviewer-2", "reviewer-3"],
        strategy="majority",
    )
    assert ensemble.name == "review-ensemble"
    assert len(ensemble.agents) == 3
    assert ensemble.strategy == "majority"
```

**Step 2: Run test to verify it fails**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_cooperation.py -v`
Expected: FAIL

**Step 3: Write cooperation.py**

```python
# src/cooperation.py
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class PipelineStep:
    role: str
    template: str
    trigger: str


@dataclass
class Pipeline:
    name: str
    steps: list[PipelineStep]

    def next_step(self, trigger: str) -> PipelineStep | None:
        for step in self.steps:
            if step.trigger == trigger:
                return step
        return None


@dataclass
class Ensemble:
    name: str
    agents: list[str]
    strategy: str  # "majority" | "unanimous" | "first"


class CooperationEngine:
    @staticmethod
    def pipeline(name: str, steps: list[PipelineStep]) -> Pipeline:
        return Pipeline(name=name, steps=steps)

    @staticmethod
    def ensemble(
        name: str, agents: list[str], strategy: str = "majority"
    ) -> Ensemble:
        return Ensemble(name=name, agents=agents, strategy=strategy)
```

**Step 4: Run tests**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_cooperation.py -v`
Expected: PASS (4 tests)

**Step 5: Commit**

```bash
git add ezagent/socialware/agent-forge/src/cooperation.py ezagent/socialware/agent-forge/tests/test_cooperation.py
git commit -m "feat(ezagent): add CooperationEngine with Pipeline and Ensemble"
```

---

### Task 9: Role Matching

**Files:**
- Create: `ezagent/socialware/agent-forge/src/role_matching.py`
- Test: `ezagent/socialware/agent-forge/tests/test_role_matching.py`

**Step 1: Write failing test**

```python
# tests/test_role_matching.py
import pytest
from agent_forge.src.role_matching import RoleMatcher, StaffingRule


def test_match_agent_preferred():
    rules = [
        StaffingRule(
            role_id="cv:mentor",
            prefer="agent_preferred",
            template="code-assistant",
            auto_spawn=True,
        ),
    ]
    matcher = RoleMatcher(rules)
    result = matcher.match("cv:mentor")
    assert result is not None
    assert result.template == "code-assistant"
    assert result.auto_spawn is True


def test_no_match():
    matcher = RoleMatcher([])
    result = matcher.match("cv:mentor")
    assert result is None


def test_auto_spawn_roles():
    rules = [
        StaffingRule(role_id="cv:mentor", prefer="agent", template="t1", auto_spawn=True),
        StaffingRule(role_id="ta:worker", prefer="human_preferred", template="t2", auto_spawn=False),
        StaffingRule(role_id="ta:reviewer", prefer="agent_preferred", template="t3", auto_spawn=True),
    ]
    matcher = RoleMatcher(rules)
    auto = matcher.auto_spawn_roles()
    assert len(auto) == 2
    role_ids = {r.role_id for r in auto}
    assert role_ids == {"cv:mentor", "ta:reviewer"}
```

**Step 2: Run test to verify it fails**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_role_matching.py -v`
Expected: FAIL

**Step 3: Write role_matching.py**

```python
# src/role_matching.py
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class StaffingRule:
    role_id: str
    prefer: str  # "agent" | "human" | "agent_preferred" | "human_preferred"
    template: str
    auto_spawn: bool = False


class RoleMatcher:
    def __init__(self, rules: list[StaffingRule]):
        self._rules = {r.role_id: r for r in rules}

    def match(self, role_id: str) -> StaffingRule | None:
        return self._rules.get(role_id)

    def auto_spawn_roles(self) -> list[StaffingRule]:
        return [r for r in self._rules.values() if r.auto_spawn]
```

**Step 4: Run tests**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_role_matching.py -v`
Expected: PASS (3 tests)

**Step 5: Commit**

```bash
git add ezagent/socialware/agent-forge/src/role_matching.py ezagent/socialware/agent-forge/tests/test_role_matching.py
git commit -m "feat(ezagent): add RoleMatcher for role_staffing config"
```

---

## Phase 3: Core class + Hooks + ClaudeCodeAdapter

### Task 10: AgentForge Core Class

**Files:**
- Create: `ezagent/socialware/agent-forge/src/core.py`
- Modify: `ezagent/socialware/agent-forge/src/__init__.py`

**Step 1: Write core.py that ties all modules together**

```python
# src/core.py
from __future__ import annotations
from pathlib import Path
from agent_forge.src.template_registry import TemplateRegistry
from agent_forge.src.instance_manager import InstanceManager
from agent_forge.src.resource_guard import ResourceGuard
from agent_forge.src.context_builder import ContextBuilder, SegmentConfig
from agent_forge.src.cooperation import CooperationEngine
from agent_forge.src.role_matching import RoleMatcher, StaffingRule
from agent_forge.src.models import AgentInstance, AgentStatus


class AgentForge:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.templates = TemplateRegistry(templates_dir=base_dir / "templates")
        self.instances = InstanceManager(
            registry=self.templates, data_dir=base_dir / "agents"
        )
        self.guard = ResourceGuard()
        self.context = ContextBuilder()
        self.cooperation = CooperationEngine()
        self._role_matcher: RoleMatcher | None = None

    def init(self) -> None:
        """Load templates from disk."""
        self.templates.load_from_dir()

    def spawn(
        self, template_id: str, agent_name: str, rooms: list[str] | None = None
    ) -> AgentInstance:
        self.guard.check_agent_limit(len(self.instances.list()))
        return self.instances.spawn(template_id, agent_name, rooms)

    def destroy(self, agent_name: str) -> None:
        self.instances.destroy(agent_name)

    def sleep(self, agent_name: str) -> None:
        self.instances.sleep(agent_name)

    def wake(self, agent_name: str) -> None:
        self.instances.wake(agent_name)

    def list_agents(self, status: AgentStatus | None = None) -> list[AgentInstance]:
        return self.instances.list(status)

    def set_role_matcher(self, rules: list[StaffingRule]) -> None:
        self._role_matcher = RoleMatcher(rules)
```

**Step 2: Update __init__.py**

```python
# src/__init__.py
from agent_forge.src.core import AgentForge
from agent_forge.src.models import (
    AgentStatus, AgentTemplate, AgentInstance,
    AgentMessage, AgentContext, AgentChunk, AgentCapabilities,
)

__all__ = [
    "AgentForge",
    "AgentStatus", "AgentTemplate", "AgentInstance",
    "AgentMessage", "AgentContext", "AgentChunk", "AgentCapabilities",
]
```

**Step 3: Commit**

```bash
git add ezagent/socialware/agent-forge/src/core.py ezagent/socialware/agent-forge/src/__init__.py
git commit -m "feat(ezagent): add AgentForge core class"
```

---

### Task 11: Hook Implementations

**Files:**
- Create: `ezagent/socialware/agent-forge/hooks/on_command.py`
- Create: `ezagent/socialware/agent-forge/hooks/on_mention.py`
- Create: `ezagent/socialware/agent-forge/hooks/auto_wake.py`
- Create: `ezagent/socialware/agent-forge/hooks/idle_check.py`
- Create: `ezagent/socialware/agent-forge/hooks/resource_guard.py`
- Create: `ezagent/socialware/agent-forge/hooks/__init__.py`

These hooks are stubs that define the interface. They will be wired to the Engine Hook Pipeline when Phase 1 of the Engine is complete. Each hook follows the pattern: check conditions -> execute action -> return result.

**Step 1: Write all hook stubs**

Write each hook as a standalone function with the signature `async def hook(event, forge: AgentForge) -> HookResult`. The full code is documented in the design doc (§4.5) with priorities and triggers. Each file should contain ~20-40 lines.

**Step 2: Commit**

```bash
git add ezagent/socialware/agent-forge/hooks/
git commit -m "feat(ezagent): add AgentForge hook stubs (on_command, on_mention, auto_wake, idle_check, resource_guard)"
```

---

### Task 12: ClaudeCodeAdapter

**Files:**
- Create: `ezagent/socialware/agent-forge/src/adapters/claude_code.py`
- Test: `ezagent/socialware/agent-forge/tests/test_claude_code_adapter.py`

**Step 1: Write failing test (mock API)**

```python
# tests/test_claude_code_adapter.py
import asyncio
from unittest.mock import AsyncMock, patch
from agent_forge.src.adapters.claude_code import ClaudeCodeAdapter
from agent_forge.src.models import AgentMessage, AgentContext, AgentChunk


def test_capabilities():
    adapter = ClaudeCodeAdapter(config={"model": "sonnet", "api_key": "test"})
    caps = adapter.capabilities()
    assert caps.streaming is True
    assert caps.tool_use is True


def test_handle_message_streaming():
    adapter = ClaudeCodeAdapter(config={"model": "sonnet", "api_key": "test"})
    msg = AgentMessage(content="hello", author="@alice:r", room_id="r1", ref_id="ref1")
    ctx = AgentContext(system_prompt="You are a bot.")

    mock_response = AsyncMock()
    mock_response.__aiter__ = AsyncMock(return_value=iter([
        {"type": "content_block_delta", "delta": {"text": "Hi "}},
        {"type": "content_block_delta", "delta": {"text": "there!"}},
        {"type": "message_stop"},
    ]))

    chunks = []
    async def collect():
        with patch.object(adapter, '_stream_api', return_value=mock_response):
            async for chunk in adapter.handle_message(msg, ctx):
                chunks.append(chunk)

    asyncio.run(collect())
    text_chunks = [c for c in chunks if c.type == "text"]
    assert len(text_chunks) >= 1
```

**Step 2: Write ClaudeCodeAdapter**

The adapter wraps the Anthropic API client with streaming support. It builds messages from the AgentContext segment and streams back AgentChunks. Implementation is ~60 lines.

**Step 3: Run tests**

Run: `cd ezagent/socialware/agent-forge && python -m pytest tests/test_claude_code_adapter.py -v`
Expected: PASS

**Step 4: Commit**

```bash
git add ezagent/socialware/agent-forge/src/adapters/claude_code.py ezagent/socialware/agent-forge/tests/test_claude_code_adapter.py
git commit -m "feat(ezagent): add ClaudeCodeAdapter with streaming support"
```

---

## Phase 4: Skills + Documentation

### Task 13: /agentforge skill file

**Files:**
- Create: `.claude/skills/agentforge.md`

Write the skill file as a Markdown document that instructs Claude Code how to handle `/agentforge` commands. It should reference the Python code under `ezagent/socialware/agent-forge/` and define the simulation room file format.

**Step 1: Write skill file**

The skill file should contain: skill metadata (name, description, trigger), command reference table, execution instructions for each command (spawn generates config files + room simulation, list reads instance data, etc.), room file format spec.

**Step 2: Commit**

```bash
git add .claude/skills/agentforge.md
git commit -m "feat(ezagent): add /agentforge Claude Code skill"
```

---

### Task 14: /socialware-creator skill file

**Files:**
- Create: `.claude/skills/socialware-creator.md`

Write the meta-skill that guides AI through creating a new Socialware.

**Step 1: Write skill file**

The skill file should contain: 4-step guided process (understand needs -> define four primitives -> define agents -> simulate interaction), output file templates, references to existing Socialware PRDs as examples.

**Step 2: Commit**

```bash
git add .claude/skills/socialware-creator.md
git commit -m "feat(ezagent): add /socialware-creator Claude Code skill"
```

---

### Task 15: Preset templates (task-worker + security-auditor)

**Files:**
- Create: `ezagent/socialware/agent-forge/templates/task-worker.toml`
- Create: `ezagent/socialware/agent-forge/templates/security-auditor.toml`

**Step 1: Write template files**

Following the same format as `code-reviewer.toml` from Task 3.

**Step 2: Commit**

```bash
git add ezagent/socialware/agent-forge/templates/
git commit -m "feat(ezagent): add task-worker and security-auditor Agent templates"
```

---

### Task 16: docs/agentforge/ technical documentation

**Files:**
- Create: `docs/agentforge/README.md`
- Create: `docs/agentforge/architecture.md`
- Create: `docs/agentforge/skill-socialware-creator.md`
- Create: `docs/agentforge/skill-agentforge.md`
- Create: `docs/agentforge/adapter-protocol.md`
- Create: `docs/agentforge/template-guide.md`
- Create: `docs/agentforge/simulation.md`

**Step 1: Write all 7 documents**

Each document follows the structure defined in the design doc (§5.2). README.md provides navigation. architecture.md shows module dependency graph. adapter-protocol.md includes the full Protocol interface with examples. template-guide.md includes the TOML format reference. simulation.md defines the Room Markdown format.

**Step 2: Commit**

```bash
git add docs/agentforge/
git commit -m "docs(ezagent): add AgentForge technical documentation (7 files)"
```

---

## Summary

| Phase | Tasks | Tests | Focus |
|-------|-------|-------|-------|
| 1 | Task 1-5 | 37 tests | Data models, Adapter Protocol, Templates, Lifecycle, Instance Manager |
| 2 | Task 6-9 | 19 tests | Resource Guard, Context Builder, Cooperation Engine, Role Matching |
| 3 | Task 10-12 | ~5 tests | Core class, Hooks, ClaudeCodeAdapter |
| 4 | Task 13-16 | — | Skills, Templates, Documentation |
| **Total** | **16 tasks** | **~61 tests** | |
