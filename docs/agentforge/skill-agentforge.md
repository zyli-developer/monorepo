# /agentforge Skill 设计规格

---

## 1. 概述

`/agentforge` 是 Claude Code 的 Agent 生命周期管理 skill。用户通过 8 个命令管理 Agent 的创建、销毁、状态切换和配置。

- **Skill 文件**：`.claude/skills/agentforge.md`
- **代码位置**：`ezagent/socialware/agent-forge/src/`
- **目标用户**：Socialware User（使用 Agent 的 App 开发者和团队管理者）

---

## 2. 命令一览

| 命令 | 参数 | 所需 Role | 说明 |
|------|------|----------|------|
| `spawn` | `--template <id> --name <name> [--rooms <r1,r2>]` | `af:operator` | 创建并激活 Agent |
| `destroy` | `--name <name>` | `af:operator` | 销毁 Agent |
| `list` | `[--status active\|sleeping\|all]` | `af:operator` | 列出 Agent 实例 |
| `wake` | `--name <name>` | `af:operator` | 唤醒 SLEEPING Agent |
| `sleep` | `--name <name>` | `af:operator` | 休眠 ACTIVE Agent |
| `config` | `--name <name> --key <key> --value <value>` | `af:admin` | 修改 Agent 配置 |
| `templates` | （无参数） | `af:operator` | 列出可用模板 |
| `register-template` | `--id <id> --adapter <type> --config <path>` | `af:admin` | 注册新模板 |

---

## 3. 各命令详细说明

### 3.1 `/agentforge spawn`

创建一个新的 Agent 实例。

**参数**：

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `--template` | string | 是 | 模板 ID（对应 `templates/{id}.toml`） |
| `--name` | string | 是 | Agent 名称（全局唯一） |
| `--rooms` | string | 否 | 逗号分隔的 Room ID 列表 |

**执行流程**：

1. 验证模板存在 → `TemplateRegistry.get(template_id)`
2. 检查 Agent 数限制 → `ResourceGuard.check_agent_limit()`
3. 创建 Agent 目录和配置文件：
   ```
   ezagent/socialware/agent-forge/agents/<name>/
   ├── config.toml
   └── soul.md
   ```
4. 创建/追加模拟 Room 文件 → `rooms/<room-id>.md`
5. AI 扮演 Agent 角色生成初始问候

**示例**：

```
/agentforge spawn --template code-reviewer --name "review-bot" --rooms "project-alpha"
```

**输出**：

```
Agent @review-bot spawned successfully.
  Template: code-reviewer
  Status: ACTIVE
  Rooms: project-alpha
```

---

### 3.2 `/agentforge destroy`

销毁一个 Agent 实例。

**参数**：

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `--name` | string | 是 | Agent 名称 |

**执行流程**：

1. 查找 Agent → `InstanceManager.get(name)`
2. 执行生命周期转换 → `AgentLifecycle.destroy()`
3. 更新 config.toml 状态为 `destroyed`
4. 在 Room 文件中追加系统消息

**示例**：

```
/agentforge destroy --name "review-bot"
```

---

### 3.3 `/agentforge list`

列出 Agent 实例。

**参数**：

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `--status` | enum | 否 | 过滤状态：`active`、`sleeping`、`all`（默认 `all`） |

**执行流程**：

1. 扫描 `agents/` 目录下所有 `config.toml`
2. 按状态过滤
3. 输出表格

**输出示例**：

```
| Name        | Template       | Status  | Rooms          | Last Active         |
|-------------|----------------|---------|----------------|---------------------|
| review-bot  | code-reviewer  | active  | project-alpha  | 2026-03-06 10:30:00 |
| worker-01   | task-worker    | sleeping| dev-room       | 2026-03-05 18:00:00 |
```

---

### 3.4 `/agentforge wake`

唤醒一个 SLEEPING 状态的 Agent。

**参数**：`--name <name>`

**执行流程**：

1. 检查 Agent 状态为 SLEEPING
2. 执行生命周期转换 → SLEEPING -> ACTIVE
3. 更新 config.toml 和 Room 文件

**示例**：

```
/agentforge wake --name "worker-01"
```

---

### 3.5 `/agentforge sleep`

将一个 ACTIVE Agent 置为休眠。

**参数**：`--name <name>`

**执行流程**：

1. 检查 Agent 状态为 ACTIVE
2. 执行生命周期转换 → ACTIVE -> SLEEPING
3. 释放 Adapter 进程
4. 更新 config.toml 和 Room 文件

**示例**：

```
/agentforge sleep --name "review-bot"
```

---

### 3.6 `/agentforge config`

修改 Agent 的运行时配置。

**参数**：

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `--name` | string | 是 | Agent 名称 |
| `--key` | string | 是 | 配置键（支持点分路径，如 `limits.max_concurrent`） |
| `--value` | string | 是 | 配置值 |

**示例**：

```
/agentforge config --name "review-bot" --key "limits.max_concurrent" --value "5"
```

---

### 3.7 `/agentforge templates`

列出所有可用的 Agent 模板。

**执行流程**：

1. 扫描 `templates/*.toml`
2. 解析模板元信息
3. 输出表格

**输出示例**：

```
| ID               | Name             | Adapter      | Description                                    |
|------------------|------------------|--------------|------------------------------------------------|
| code-reviewer    | Code Reviewer    | claude-code  | Automated code review agent for PR quality...  |
| task-worker      | Task Worker      | claude-code  | General-purpose task execution agent...        |
| security-auditor | Security Auditor | claude-code  | Security vulnerability analysis agent...       |
```

---

### 3.8 `/agentforge register-template`

注册一个新的 Agent 模板。

**参数**：

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `--id` | string | 是 | 模板 ID（全局唯一） |
| `--adapter` | string | 是 | Adapter 类型（`claude-code`、`gemini`、`custom`） |
| `--config` | string | 是 | TOML 配置文件路径 |

**执行流程**：

1. 读取指定 TOML 配置文件
2. 验证 schema
3. 复制到 `templates/{id}.toml`
4. 注册到 TemplateRegistry

**示例**：

```
/agentforge register-template --id "doc-writer" --adapter "claude-code" --config "./my-template.toml"
```

---

## 4. Room 模拟格式

每次 `spawn`、`destroy`、`wake`、`sleep` 操作后，skill 会在 `rooms/` 目录下创建或追加模拟 Room 交互文件。详见 [simulation.md](simulation.md)。

---

## 5. 配置文件格式

### config.toml

Agent 实例的运行时配置，位于 `agents/<name>/config.toml`：

```toml
[agent]
name = "review-bot"
template_id = "code-reviewer"
status = "active"

[agent.config]
model = "sonnet"
allowed_tools = ["Read", "Search", "Bash(read-only)"]

[agent.limits]
max_concurrent = 3
max_context_messages = 20
max_context_tokens = 8000
api_budget_daily = 500

[agent.lifecycle]
auto_start = true
idle_timeout = "1h"
auto_wake_on_mention = true

[agent.rooms]
list = ["project-alpha"]
```

### soul.md

Agent 的 System Prompt，位于 `agents/<name>/soul.md`。内容从模板的 `soul_template` 字段生成，可后续手动修改。

```markdown
# Review-Bot

You are a code reviewer working in the ezagent collaborative platform.

## Behavior Guidelines
- Focus on code quality, security vulnerabilities, and best practices
- Be concise and actionable in your feedback
- If unsure, ask for clarification rather than guessing
```

详见 [template-guide.md](template-guide.md) 中的 soul_template 编写指南。
