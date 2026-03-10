import pytest
from pathlib import Path
from agent_forge.src.instance_manager import InstanceManager
from agent_forge.src.template_registry import TemplateRegistry
from agent_forge.src.models import AgentStatus, AgentTemplate

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib


@pytest.fixture
def forge_env(tmp_path):
    """Set up AgentForge environment with template and spawned agent."""
    templates_dir = tmp_path / "templates"
    templates_dir.mkdir()
    agents_dir = tmp_path / "agents"
    agents_dir.mkdir()

    registry = TemplateRegistry(templates_dir=templates_dir)
    registry.register(AgentTemplate(
        id="test-tmpl", name="Test Template", adapter="claude-code",
        config={"model": "sonnet", "allowed_tools": ["Read", "Write"], "max_tokens": 4096},
        default_role="af:agent",
        soul_template="# Test Agent\n\nYou are a test agent.",
        description="A test template",
    ))
    manager = InstanceManager(registry=registry, data_dir=agents_dir)
    manager.spawn(template_id="test-tmpl", agent_name="test-bot", rooms=["room-a"])
    return manager, registry, tmp_path


def test_export_creates_file(forge_env):
    mgr, _, base = forge_env
    out = mgr.export_agent("test-bot", output_dir=base)
    assert out.exists()
    assert out.name == "test-bot.agent.toml"


def test_export_file_contains_all_sections(forge_env):
    mgr, _, base = forge_env
    out = mgr.export_agent("test-bot", output_dir=base)
    with open(out, "rb") as f:
        data = tomllib.load(f)
    assert "export" in data
    assert data["export"]["version"] == "1.0"
    assert "template" in data
    assert data["template"]["id"] == "test-tmpl"
    assert "agent" in data
    assert data["agent"]["name"] == "test-bot"
    assert "soul" in data
    assert "test agent" in data["soul"]["content"].lower()


def test_export_nonexistent_raises(forge_env):
    mgr, _, base = forge_env
    with pytest.raises(KeyError, match="not found"):
        mgr.export_agent("ghost", output_dir=base)


def test_export_preserves_template_config(forge_env):
    mgr, _, base = forge_env
    out = mgr.export_agent("test-bot", output_dir=base)
    with open(out, "rb") as f:
        data = tomllib.load(f)
    assert data["template"]["config"]["model"] == "sonnet"
    assert data["template"]["config"]["allowed_tools"] == ["Read", "Write"]
