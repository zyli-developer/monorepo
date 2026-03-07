---
name: socialware-creator
description: Meta-skill that guides AI through creating a new Socialware definition. Use when users want to design a new Socialware with its four primitives (Role, Arena, Commitment, Flow), Agent templates, and simulation room.
---

# /socialware-creator — Create a New Socialware

## Overview

This skill guides you through creating a complete Socialware from scratch. A Socialware is a programmable organization pattern built on four primitives: **Role**, **Arena**, **Commitment**, and **Flow**.

After completing the guided process, this skill produces:
- PRD document
- Socialware manifest and templates
- An AgentForge skill for the new Socialware
- Simulation Room file

## Prerequisites

- Familiarity with `docs/specs/socialware-spec.md` (four primitives)
- Existing Socialware PRDs as reference: `docs/socialware/*.md`

## Guided Process

### Step 1: Understand the Need

Ask the user:

> **"你的 Socialware 要解决什么问题？服务哪些角色？"**

Gather:
- **Problem statement**: What organizational challenge does this Socialware address?
- **Target users**: Who are the human participants? Who are the AI agents?
- **Success criteria**: How do we know it's working?

### Step 2: Define Four Primitives

Guide the user through each primitive:

#### Role（角色）
> **"谁参与？各自能做什么？"**

- List all participant roles (human and agent)
- Define permissions per role
- Specify which roles can be filled by agents (prefer: agent/human/agent_preferred/human_preferred)

Output format:
```toml
[[roles]]
id = "{ns}:{role-name}"
name = "Role Display Name"
permissions = ["action1", "action2"]
prefer = "agent_preferred"  # agent | human | agent_preferred | human_preferred
```

#### Arena（边界）
> **"边界是什么？哪些是 internal/external？"**

- Define the scope boundary (what's inside vs outside)
- List internal content types (messages, events within the Socialware)
- List external interfaces (APIs, integrations, bridged content)

#### Commitment（承诺）
> **"参与者之间有什么承诺和 SLA？"**

- Define commitments between roles
- Set SLA parameters (response time, quality thresholds)
- Specify consequences for broken commitments

#### Flow（状态流转）
> **"状态如何流转？"**

- Define the state machine for the core workflow
- List transitions with triggers and guards
- Identify which transitions are automated vs manual

Output format:
```
state_a ──[trigger / guard]──> state_b
```

### Step 3: Define Agent Roles

> **"需要哪些 Agent？每个 Agent 的职责是什么？"**

For each agent:
- Name and role mapping
- Adapter type (default: claude-code)
- Template configuration (model, tools, soul)
- Lifecycle settings (idle_timeout, auto_wake)

### Step 4: Simulate Interaction

Create a simulation Room file demonstrating one complete workflow cycle:

1. User initiates action
2. Socialware processes (spawn agents if needed)
3. Agents respond and collaborate
4. Workflow completes

## Output Files

After the guided process, generate these files:

```
docs/socialware/{name}-prd.md              # PRD document
docs/socialware/{name}-user-journey.md     # User Journey document
ezagent/socialware/{name}/
  ├── manifest.toml                         # Socialware declaration
  ├── templates/                            # Agent templates
  │   ├── {role-a}.toml
  │   └── {role-b}.toml
  └── agents/                               # Example agent configs (empty initially)
.claude/skills/{name}.md                    # AgentForge skill for this Socialware
rooms/{name}-hq.md                          # Simulation Room interaction
```

### manifest.toml Template

```toml
[socialware]
id = "{name}"
name = "{Display Name}"
namespace = "{ns}"
version = "0.1.0"

[declaration]
content_types = ["{ns}:type1", "{ns}:type2"]
hooks = ["hook1", "hook2"]
roles = ["{ns}:role1", "{ns}:role2"]
flows = ["{flow_name}"]

[commands]
# Define Socialware-specific commands

[dependencies]
extensions = []
socialware = ["agent-forge"]  # Most Socialware depend on AgentForge

[policy]
# Socialware-specific policy settings
```

### Agent Template (.toml) Template

```toml
id = "{role-name}"
name = "{Role Display Name}"
adapter = "claude-code"
default_role = "{ns}:{role}"
description = "Description of what this agent does."
soul_template = """# {Role Name}

You are a {role description} working in the {Socialware name} system.

## Your Responsibilities
- Responsibility 1
- Responsibility 2

## Interaction Guidelines
- Guideline 1
- Guideline 2
"""

[config]
model = "sonnet"
allowed_tools = ["Read", "Search"]
max_tokens = 4096
```

## Existing Socialware Examples

Reference these when creating new Socialware:

| Socialware | PRD | Purpose |
|-----------|-----|---------|
| AgentForge | `docs/socialware/agentforge-prd.md` | Agent lifecycle management |
| TaskArena | `docs/socialware/taskarena-prd.md` | Task assignment and review |
| CodeViber | `docs/socialware/codeviber-prd.md` | Collaborative coding sessions |
| EventWeaver | `docs/socialware/eventweaver-prd.md` | Event-driven automation |
| ResPool | `docs/socialware/respool-prd.md` | Resource provisioning |

## References

- Four Primitives: `docs/specs/socialware-spec.md`
- Architecture: `docs/specs/architecture.md`
- AgentForge PRD: `docs/socialware/agentforge-prd.md`
- Design Doc: `docs/plans/2026-03-06-socialware-creator-agentforge-design.md`
