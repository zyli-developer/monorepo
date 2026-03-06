---
name: agentforge
description: Manage AI Agent lifecycle in the EZAgent42 platform. Use when users invoke /agentforge commands to spawn, destroy, list, wake, sleep, or configure agents.
---

# /agentforge — Agent Lifecycle Management

## Overview

AgentForge manages AI Agent instances within EZAgent42 Rooms. This skill handles all `/agentforge` commands by generating configuration files, managing agent state, and simulating Room interactions.

**Code location:** `ezagent/socialware/agent-forge/`

## Commands

| Command | Usage | Description |
|---------|-------|-------------|
| `/agentforge spawn` | `--template <id> --name <name> [--rooms <room1,room2>]` | Create and activate an Agent instance |
| `/agentforge destroy` | `--name <name>` | Destroy an Agent instance |
| `/agentforge list` | `[--status active\|sleeping\|all]` | List Agent instances |
| `/agentforge wake` | `--name <name>` | Wake a sleeping Agent |
| `/agentforge sleep` | `--name <name>` | Put an Agent to sleep |
| `/agentforge config` | `--name <name> --key <key> --value <value>` | Modify Agent configuration |
| `/agentforge templates` | | List available Agent templates |
| `/agentforge register-template` | `--id <id> --adapter <type> --config <toml-path>` | Register a new template |

## Execution: `/agentforge spawn`

When the user runs `/agentforge spawn --template <id> --name <name>`:

1. **Verify template exists** — Check `ezagent/socialware/agent-forge/templates/<id>.toml`
2. **Generate Agent config** — Create directory and files:
   ```
   ezagent/socialware/agent-forge/agents/<name>/
   ├── config.toml      # Instance configuration
   └── soul.md          # Agent personality (from template soul_template)
   ```
3. **Generate config.toml:**
   ```toml
   [agent]
   name = "<name>"
   template_id = "<id>"
   status = "active"

   [agent.config]
   # Inherited from template config
   model = "sonnet"

   [agent.limits]
   max_concurrent = 3
   api_budget_daily = 500

   [agent.lifecycle]
   auto_start = true
   idle_timeout = "1h"
   auto_wake_on_mention = true

   [agent.rooms]
   list = ["<room-id>"]
   ```
4. **Create/update Room simulation file** — Append to `rooms/<room-id>.md`:
   ```markdown
   ### [HH:MM] @agentforge (system)
   > Agent @<name> spawned successfully. Template: <id>, Status: ACTIVE

   ### [HH:MM] @<name>
   [AI generates initial greeting based on soul.md]
   ```
5. **AI simulates Agent's first response** — Read soul.md, generate an in-character greeting

## Execution: `/agentforge destroy`

1. Update `agents/<name>/config.toml` status to "destroyed"
2. Append to Room file:
   ```markdown
   ### [HH:MM] @agentforge (system)
   > Agent @<name> destroyed.
   ```

## Execution: `/agentforge list`

1. Scan `ezagent/socialware/agent-forge/agents/` for config.toml files
2. Display table: Name | Template | Status | Rooms | Last Active

## Execution: `/agentforge wake` / `/agentforge sleep`

1. Update `agents/<name>/config.toml` status
2. Append status change to Room file

## Execution: `/agentforge templates`

1. Scan `ezagent/socialware/agent-forge/templates/*.toml`
2. Display table: ID | Name | Adapter | Description

## Room File Format

Room simulation files live in `rooms/` at the project root. Format:

```markdown
# Room: <room-id>

## Members
- @<user> (role)
- @<agent-name> (af:agent, role)

## Timeline

### [HH:MM] @<sender>
Message content here.

### [HH:MM] @<sender> (system)
> System message (spawn, destroy, status change)

### [HH:MM] @<agent-name>
Agent response (AI-generated, in-character based on soul.md)
```

## Available Templates

Preset templates in `ezagent/socialware/agent-forge/templates/`:

| Template | Purpose | Adapter |
|----------|---------|---------|
| `code-reviewer` | PR quality and security review | claude-code |
| `task-worker` | General task execution | claude-code |
| `security-auditor` | Security vulnerability analysis | claude-code |

## References

- PRD: `docs/socialware/agentforge-prd.md`
- User Journey: `docs/socialware/agentforge-user-journey.md`
- Code: `ezagent/socialware/agent-forge/src/`
- Design: `docs/plans/2026-03-06-socialware-creator-agentforge-design.md`
