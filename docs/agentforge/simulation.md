# 模拟交互规范

---

## 1. 概述

AgentForge 当前采用**方案 B（模拟交互）**：在 Claude Code 中通过 Markdown Room 文件模拟 Agent 与用户的对话。这既是 Agent 行为的演示工具，也是 Socialware 设计的验收手段。

当 Engine Phase 1 完成后，模拟 Room 文件的格式将与实际 Room 的 Timeline 数据结构对齐。

---

## 2. Room 文件格式

Room 模拟文件存放在项目根目录的 `rooms/` 目录下，文件名格式为 `{room-id}.md`。

### 基本结构

```markdown
# Room: {room-id}

## Members
- @{user} ({role})
- @{agent-name} (af:agent, {socialware-role})

## Timeline

### [{HH:MM}] @{sender}
消息内容。

### [{HH:MM}] @{sender} (system)
> 系统消息内容（spawn、destroy、状态变更等）

### [{HH:MM}] @{agent-name}
Agent 响应内容（AI 生成，基于 soul.md 角色扮演）
```

### 各部分说明

#### Room 标题

```markdown
# Room: respool-user-id-hq
```

Room ID 通常由 Socialware 名称和用途组成。

#### Members 部分

列出 Room 的所有参与者及其角色：

```markdown
## Members
- @alice (rp:consumer)
- @creator (af:agent, rp:provider)
- @monitor (af:agent, rp:auditor)
```

- 人类参与者：`@name (socialware-role)`
- Agent 参与者：`@name (af:agent, socialware-role)`

#### Timeline 部分

按时间顺序记录消息序列。

---

## 3. 消息序列格式

### 用户消息

```markdown
### [10:03] @alice
@creator 请帮我创建一个 2U4G 的 ECS
```

### 系统消息

系统消息用于记录 AgentForge 的操作结果（spawn、destroy、状态变更）：

```markdown
### [10:01] @agentforge (system)
> Agent @creator spawned successfully. Template: resource-creator, Status: ACTIVE
```

系统消息使用 `>` 引用格式，发送者标记为 `@agentforge (system)`。

### Agent 响应

Agent 的消息应基于其 soul.md 角色扮演：

```markdown
### [10:02] @creator
我已经启动了。需要你的登陆认证：https://console.example.com/login
当前可用资源：ECS (2U4G/4U8G/8U16G), RDS (MySQL/PostgreSQL)
```

### 命令消息

EXT-15 Command 格式的消息：

```markdown
### [10:01] @alice
/af:spawn --template resource-creator --name "creator"
```

---

## 4. AI 角色扮演规则

在模拟交互中，AI 需要扮演 Agent 角色生成响应。需遵守以下规则：

### 4.1 角色一致性

- Agent 的行为必须与其 `soul.md`（soul_template）一致
- 回复风格应符合角色定位（审查者应严谨，执行者应主动）
- 不跳出角色范围回答问题

### 4.2 消息格式

- 使用 Agent 的 `@name` 作为发送者
- 包含时间戳 `[HH:MM]`
- 内容应简洁实用，避免过长

### 4.3 首次响应

Agent spawn 后的第一条消息应包含：

1. 自我介绍（基于 soul_template）
2. 能力说明或可用操作
3. 等待用户指令的提示

### 4.4 交互节奏

- 用户消息后，Agent 应在下一个时间点响应
- 长任务应分多条消息报告进度
- 系统消息（spawn/destroy）应即时出现

---

## 5. 完整示例：spawn Agent 并交互

```markdown
# Room: project-alpha-dev

## Members
- @alice (af:operator)
- @review-bot (af:agent, ta:reviewer)

## Timeline

### [10:01] @alice
/af:spawn --template code-reviewer --name "review-bot"

### [10:01] @agentforge (system)
> Agent @review-bot spawned successfully. Template: code-reviewer, Status: ACTIVE

### [10:01] @review-bot
I'm now active in this room. I can help with code reviews -- just @mention me with a PR number or paste code you'd like reviewed.

I focus on:
- Code quality and best practices
- Security vulnerabilities
- Performance considerations

### [10:05] @alice
@review-bot check this function for issues:

```python
def get_user(id):
    query = f"SELECT * FROM users WHERE id = {id}"
    return db.execute(query)
```

### [10:05] @review-bot
**Review Summary:** Found 1 critical issue.

**Critical: SQL Injection**
- The `id` parameter is directly interpolated into the SQL query string
- An attacker could pass `1 OR 1=1` to dump the entire table

**Remediation:**
```python
def get_user(id: int) -> dict:
    query = "SELECT * FROM users WHERE id = ?"
    return db.execute(query, (id,))
```

**Additional suggestions:**
- Add type annotation for `id` parameter
- Consider returning a typed dataclass instead of raw dict

**Recommendation:** Request Changes
```

---

## 6. 模拟与实际 Room 的关系

| 维度 | 模拟 Room（当前） | 实际 Room（未来） |
|------|------------------|------------------|
| 存储 | Markdown 文件 (`rooms/*.md`) | CRDT Timeline + Content Objects |
| 消息格式 | `### [HH:MM] @sender` | Timeline Ref + Content Object |
| Members | Markdown 列表 | Room membership（Identity + Role） |
| 状态管理 | 文件级别手动更新 | AgentLifecycle Flow 自动管理 |
| @mention | 文本匹配 | EXT-06 Channel + Body 引用解析 |
| 流式输出 | 不支持（完整输出） | EXT-01 Mutable Content 实时更新 |
| Hook 触发 | 无（AI 模拟行为） | Hook Pipeline 自动触发 |

### 格式对齐原则

模拟 Room 文件的格式设计遵循以下原则，确保未来平滑过渡：

1. **Members 对应 Room membership**：每个 `@name (role)` 对应一个 Identity + Role 绑定
2. **Timeline 对应 Timeline Index**：每条 `### [HH:MM] @sender` 对应一个 Timeline Ref
3. **系统消息对应 content_type**：`@agentforge (system)` 消息对应 `af:instance.*` content_type
4. **命令消息对应 EXT-15**：`/af:spawn` 格式与 EXT-15 Command 一致
