---
name: agentforge
description: Manage AI Agent lifecycle in the EZAgent42 platform. Use when users invoke /agentforge commands to spawn, destroy, list, wake, sleep, configure, or chat with agents.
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
| `/agentforge register-template` | `--id <id> --adapter <type> --config <toml-path>` | Register an existing toml file as template |
| `/agentforge create-template` | | Guided creation of a new Agent template |
| `/agentforge chat` | `--name <name>` | Start a conversation with an Agent |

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

## Execution: `/agentforge create-template`

Guided creation of a new Agent template. AI asks questions one at a time, then generates the toml file.

**Step 1: Ask for basic info**

> "你想创建什么角色的 Agent？请简单描述它的职责。"

From the answer, derive:
- `id` — lowercase kebab-case (e.g., `api-tester`, `doc-writer`, `translator`)
- `name` — display name (e.g., `API Tester`, `Doc Writer`, `Translator`)
- `description` — one sentence summary

**Step 2: Ask for capabilities**

> "这个 Agent 需要哪些能力？"
>
> 1. 只读（只能读取文件和搜索） — 适合审查、分析类
> 2. 读写（可以修改文件） — 适合编码、修改类
> 3. 完全控制（可以执行任意命令） — 适合运维、部署类

Map to `allowed_tools`:
- 只读 → `["Read", "Search", "Grep", "Glob", "Bash(read-only)"]`
- 读写 → `["Read", "Write", "Edit", "Search", "Grep", "Glob", "Bash(read-only)"]`
- 完全控制 → `["Read", "Write", "Edit", "Search", "Grep", "Glob", "Bash"]`

**Step 3: Ask for persona**

> "请描述这个 Agent 的行为准则（或者我根据你的描述自动生成）："

If the user provides guidelines, use them. If the user says "自动生成", generate a soul_template following this structure:

```
# {Name}

You are a {role description} working in the ezagent collaborative platform.

## Your Responsibilities
- ...
- ...

## Interaction Guidelines
- ...
- ...
```

**Step 4: Generate template file**

Write to `ezagent/socialware/agent-forge/templates/<id>.toml` with the exact same format as existing templates (code-reviewer.toml, task-worker.toml, security-auditor.toml):

```toml
id = "<id>"
name = "<name>"
adapter = "claude-code"
default_role = "af:agent"
description = "<description>"
soul_template = """<soul content>"""

[config]
model = "sonnet"
allowed_tools = [<tools>]
max_tokens = 4096
```

**Step 5: Confirm**

> "模板 `<id>` 已创建。你可以用以下命令创建 Agent："
> ```
> /agentforge spawn --template <id> --name <your-agent-name>
> ```

## Execution: `/agentforge chat`

When the user runs `/agentforge chat --name <name>`:

1. **Load Agent config** — Read `ezagent/socialware/agent-forge/agents/<name>/config.toml`
   - If Agent status is `sleeping`, auto-wake it (update status to `active`)
   - If Agent status is `destroyed`, report error and stop
2. **Load Agent persona** — Read `ezagent/socialware/agent-forge/agents/<name>/soul.md`
   - This becomes your **system prompt** for the duration of the chat
3. **Load tool restrictions** — Read the Agent's template from `ezagent/socialware/agent-forge/templates/<template_id>.toml`
   - Only use tools listed in `config.allowed_tools`:
     - `Read` → use the Read tool freely
     - `Search` / `Grep` / `Glob` → use for code search
     - `Bash(read-only)` → only run read-only commands (ls, cat, git log, etc.), never modify files
     - `Write` / `Edit` → only if explicitly listed, use to modify files
     - `Bash` → only if explicitly listed, use for any shell command
   - **Do NOT use tools not in the allowed_tools list**
4. **Load conversation history** — Read the Room file for this Agent's room, extract prior messages as context
5. **Enter chat mode** — Respond as `@<name>` (the Agent), following the persona in soul.md:
   - Stay in character based on soul.md at all times
   - Use allowed tools to do real work (read code, search files, run commands) when the user asks
   - After each exchange, append both the user's message and Agent's response to the Room file:
     ```markdown
     ### [HH:MM] @<user>
     <user's message>

     ### [HH:MM] @<name>
     <Agent's response>
     ```
6. **Exit chat mode** — When the user says "退出", "exit", "/agentforge" (another command), or clearly changes topic:
   - Append a system message to the Room file:
     ```markdown
     ### [HH:MM] @agentforge (system)
     > Chat session with @<name> ended.
     ```
   - Resume normal Claude Code behavior

### Chat Mode Behavior Rules

- **Identity**: You ARE the Agent. Use first person. Do not mention "as an AI" or break character.
- **Capabilities**: Use allowed tools actively. If asked to review code, actually read the files. If asked to find bugs, actually search the codebase.
- **Boundaries**: If asked to do something outside your allowed_tools, say "这超出了我的权限范围" and suggest which Agent template could handle it.
- **Persistence**: The Room file is the conversation log. Always append to it so history is preserved across sessions.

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
