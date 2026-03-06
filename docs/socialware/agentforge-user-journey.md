# AgentForge — User Journey v0.1

> **状态**：Draft
> **日期**：2026-03-06
> **前置文档**：agentforge-prd.md (§2 使用场景)
> **定位**：AgentForge PRD 的补充文档——将使用场景展开为端到端用户旅程

---

## 概述

本文档以 `agentforge-prd.md` §2 的 4 个使用场景为骨架，将每个场景展开为完整的 User Journey，包含：

- **消息序列**：谁发了什么 content_type，按时间线排列
- **Hook 触发链**：哪些 Hook 在什么时候被触发
- **状态转换**：Agent Lifecycle Flow 的具体 transition
- **用户看到什么**：Chat UI 中的交互点和视觉反馈

---

## Journey 1: 创建 Code Review Agent

> 对应 agentforge-prd.md §2 场景 1

**触发**：Operator 想在 Room 中创建一个自动审查 PR 的 Agent
**前置条件**：Room 已启用 AgentForge（`ext.runtime.enabled: ["af"]`）；Operator 持有 `af:operator` Role

### 消息序列

| # | 发送者 | content_type | body 摘要 | Hook 触发 |
|---|--------|-------------|-----------|----------|
| 1 | Operator | ext.command | `/af:spawn --template code-reviewer --name "Review-Bot"` | af.resource_guard (pre_send) |
| 2 | AgentForge | af:instance.spawn | {agent_name: "Review-Bot", template_id: "code-reviewer", status: "CREATED"} | af.on_command (after_write) |
| 3 | AgentForge | identity.create | {entity_id: "@review-bot:relay-a.example.com", entity_type: "agent"} | identity.verify (after_write) |
| 4 | AgentForge | room.join | {entity_id: "@review-bot:...", room_id: current_room} | -- |
| 5 | AgentForge | af:role.grant | {entity_id: "@review-bot:...", role: "af:agent"} | -- |
| 6 | AgentForge | ext.command_result | {status: "success", message: "Review-Bot is now active"} | -- |

### 状态转换

```
CREATED ──[spawn 完成, Identity 创建, 加入 Room]──> ACTIVE
```

### 用户看到什么

1. Operator 输入 `/af` 时，命令自动补全菜单弹出，显示 `af:spawn`、`af:list` 等选项
2. 选择 `/af:spawn` 后，输入框提示 `--template` 和 `--name` 参数
3. 回车后，消息气泡显示命令 badge：`af:spawn`
4. 数秒后，消息下方出现 command_result card：绿色 "Success" + "Review-Bot is now active"
5. Room 成员列表中出现 Review-Bot，Profile 显示为 "Review-Bot (Agent, Code Reviewer)"
6. Room 中出现一条系统消息："Review-Bot has joined the room"

---

## Journey 2: Agent 处理 @mention 消息

> 对应 agentforge-prd.md §2 场景 2

**触发**：Collaborator 在 Room 中 @mention 一个 ACTIVE 状态的 Agent
**前置条件**：Agent 已在 Room 中且状态为 ACTIVE；Collaborator 是 Room 成员

### 消息序列

| # | 发送者 | content_type | body 摘要 | Hook 触发 |
|---|--------|-------------|-----------|----------|
| 1 | Alice | message | "@Review-Bot check PR #501 for SQL injection risks" | af.on_mention (after_write) |
| 2 | AgentForge | ext.presence.update | {entity_id: "@review-bot:...", status: "typing"} | -- |
| 3 | Review-Bot | message (mutable) | "[streaming...] Reviewing PR #501..." | -- |
| 3' | Review-Bot | message (mutable update) | "[完整审查结果] Found 2 potential SQL injection..." | -- |

### Hook 触发链（详细）

```
Alice 发送消息
  -> timeline_index.insert (after_write)
  -> af.on_mention [p105]: 检测到 body 含 @review-bot 引用
     -> 构建 Conversation Segment:
        1. 检查 Thread: 无 thread_id
        2. 回溯 reply_to chain: 无 reply_to
        3. 补充同 Channel 近期消息（最近 20 条）
     -> 检查 Agent 状态: ACTIVE
     -> af.resource_guard: 并发数 < max_concurrent (3)
     -> 调用 ClaudeCodeAdapter.handle_message()
        - system_prompt = soul.md 内容
        - context = Conversation Segment
        - model = sonnet
  -> Adapter 流式输出
     -> EXT-01 Mutable Content 实时更新消息
  -> 输出完成，更新 Presence 为 idle
```

### 用户看到什么

1. Alice 输入 `@` 时，@mention 自动补全弹出，显示 Room 内所有成员（含 Agent）
2. 选择 @Review-Bot，输入问题，回车发送
3. Review-Bot 的头像旁出现 "typing..." 动画（EXT-09 Presence）
4. 消息区域出现 Review-Bot 的回复，内容实时流式更新（文字逐渐出现）
5. 流式输出完成后，"typing..." 消失，消息变为最终版本
6. 如果 Agent 引用了代码，消息中出现语法高亮的代码块

---

## Journey 3: Agent 休眠与自动唤醒

> 对应 agentforge-prd.md §2 场景 3

**触发**：Agent 空闲超过 idle_timeout；后续有人 @mention 该 Agent
**前置条件**：Agent 状态为 ACTIVE；config.lifecycle.idle_timeout = "1h"

### 消息序列

**Phase A: 休眠**

| # | 发送者 | content_type | body 摘要 | Hook 触发 |
|---|--------|-------------|-----------|----------|
| 1 | AgentForge | af:instance.sleep | {agent_name: "Review-Bot", reason: "idle_timeout"} | af.idle_check (periodic) |
| 2 | AgentForge | ext.presence.update | {entity_id: "@review-bot:...", status: "offline"} | -- |

**Phase B: 唤醒（两天后）**

| # | 发送者 | content_type | body 摘要 | Hook 触发 |
|---|--------|-------------|-----------|----------|
| 3 | Bob | message | "@Review-Bot review this commit" | af.on_mention (after_write) |
| 4 | -- | -- | -- | af.auto_wake [p104]: 检测到 Agent 为 SLEEPING + auto_wake_on_mention=true |
| 5 | AgentForge | af:instance.wake | {agent_name: "Review-Bot", reason: "mention_wake"} | -- |
| 6 | AgentForge | ext.presence.update | {entity_id: "@review-bot:...", status: "typing"} | -- |
| 7 | Review-Bot | message (mutable) | "[审查结果]..." | -- |

### 状态转换

```
ACTIVE ──[idle_timeout 1h]──> SLEEPING ──[@mention + auto_wake]──> ACTIVE
```

### 用户看到什么

1. **休眠时**：Review-Bot 在成员列表中的状态圆点变为灰色（offline），无系统通知（静默休眠）
2. **唤醒时**：Bob @mention Review-Bot 后，等待 2-5 秒（Adapter 重建时间）
3. Review-Bot 状态圆点变为绿色（online），出现 "typing..." 动画
4. 正常输出审查结果——**Bob 不需要知道 Agent 之前是休眠状态**
5. 核心 UX 原则：@mention 是万能的。用户无需关心 Agent 状态

---

## Journey 4: 多 Agent 协作 Pipeline

> 对应 agentforge-prd.md §2 场景 4

**触发**：一个任务需要经过 coding -> review -> testing 三个阶段，每个阶段由不同 Agent 处理
**前置条件**：Room 启用 AgentForge + TaskArena；三个 Agent（@coder-bot, @reviewer-bot, @tester-bot）已 spawn 且 ACTIVE；TaskArena 的 task_lifecycle Flow 已配置

### 消息序列

| # | 发送者 | content_type | body 摘要 | Hook 触发 |
|---|--------|-------------|-----------|----------|
| 1 | Alice | ta:task.propose | {title: "Implement user auth", type: "assigned"} | ta.on_propose (after_write) |
| 2 | TaskArena | ta:task.assign | {worker: "@coder-bot", task_id: "task-101"} | af.on_mention [p105] |
| 3 | @coder-bot | message (mutable) | "[coding...] Implementing auth module..." | -- |
| 4 | @coder-bot | ta:task.submit | {task_id: "task-101", deliverable: "..."} | ta.on_submit (after_write) |
| 5 | TaskArena | -- | Flow transition: coding -> in_review | ta.assign_reviewers |
| 6 | TaskArena | ta:task.assign_review | {reviewer: "@reviewer-bot", task_id: "task-101"} | af.on_mention [p105] |
| 7 | @reviewer-bot | ta:verdict.approved | {score: 0.9, feedback: "LGTM"} | ta.compute_consensus |
| 8 | TaskArena | -- | Flow transition: in_review -> testing | -- |
| 9 | TaskArena | ta:task.assign_test | {tester: "@tester-bot", task_id: "task-101"} | af.on_mention [p105] |
| 10 | @tester-bot | ta:verdict.approved | {score: 0.95, feedback: "All tests pass"} | ta.compute_consensus |
| 11 | TaskArena | -- | Flow transition: testing -> approved | ta.settle_reward |

### 状态转换

```
draft ──[propose]──> open ──[assign @coder-bot]──> coding
  ──[submit]──> in_review ──[assign @reviewer-bot, approved]──> testing
  ──[assign @tester-bot, approved]──> approved ──[settle]──> completed
```

### 用户看到什么

1. Alice 发布任务后，任务卡片出现在 Room 中（structured_card renderer，badge: "Open"）
2. @coder-bot 开始工作，消息实时流式更新
3. @coder-bot 提交后，任务卡片 badge 自动变为 "In Review"（CRDT-reactive）
4. @reviewer-bot 被自动唤醒（如果是 SLEEPING），开始审查
5. 审查通过，badge 变为 "Testing"
6. @tester-bot 被自动唤醒，执行测试
7. 测试通过，badge 变为 "Approved"（绿色）
8. 如果 Room 启用了 kanban tab（Index renderer），Alice 可以在看板视图中看到任务卡片从左到右自动流转
9. **全程 Alice 只需发布任务，三个 Agent 自动串联完成**。Alice 在任何节点都可以发送 Message 介入
