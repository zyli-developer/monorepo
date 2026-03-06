# Ext-Render — Socialware 开发者渲染指南 v0.1

> **状态**：Draft
> **日期**：2026-03-06
> **前置文档**：ezagent-chat-ui-spec-v0.1.1, ezagent-bus-spec-v0.9.1
> **目标读者**：Socialware 开发者
> **定位**：产品文档——解释如何为 Socialware 配置 UI 渲染

---

## 1. 概述

### 1.1 一句话

> 你写了一个 Socialware。用户在 Chat UI 中如何"看到"它？答案是 **renderer 声明**。

### 1.2 核心概念

ezagent 的四原语（DataType、Hook、Annotation、Index）和 Socialware 四原语（Role、Arena、Commitment、Flow）都可以附带一个 `renderer` 字段。这个字段告诉 Chat UI："这条数据应该长什么样"。

```
你的 Socialware 声明                     Chat UI 渲染结果
┌────────────────────────┐              ┌────────────────────────┐
│ DataType.renderer      │ ──────────>  │ 消息气泡（卡片/文本）    │
│ Annotation.renderer    │ ──────────>  │ 气泡装饰（reactions等）  │
│ Flow.renderer          │ ──────────>  │ 交互按钮 + 状态 badge   │
│ Index.renderer         │ ──────────>  │ Room Tab（看板/日历等）  │
└────────────────────────┘              └────────────────────────┘
```

**关键设计**：

- `renderer` 字段**不影响协议层行为**。CRDT 同步、Hook 执行、Annotation 计算一律不受影响。
- 没有 `renderer` 字段？没关系——Chat UI 会**自动生成** UI（Level 0）。
- 想要更好看？加一个 `renderer` 声明（Level 1），不写前端代码。
- 想要完全自定义？用 Widget SDK 写 React 组件（Level 2）。

### 1.3 与 chat-ui-spec 的关系

本文档是 Socialware 开发者的**实践指南**。架构定义见 `docs/products/chat-ui-spec.md`：

| 本文档 | chat-ui-spec |
|--------|-------------|
| "怎么写 renderer 声明" | "Render Pipeline 如何工作" |
| 开发者视角，按场景组织 | 架构视角，按层级组织 |
| 聚焦 Level 0 和 Level 1 | 覆盖全部三级 |

---

## 2. 快速开始

以 TaskArena 的任务卡片为例，展示从零到 renderer 声明的完整过程。

### Step 1: 写一个 DataType（无 renderer）

```yaml
# TaskArena 的任务 DataType 声明
DataType:
  id: "ta_task"
  storage_type: crdt_map
  schema:
    title:       string
    description: string
    reward:      integer
    currency:    string
    deadline:    datetime
    status:      string
```

**UI 效果（Level 0 自动生成）**：

```
┌──────────────────────────────┐
│  ta_task                      │  <- DataType ID 作为标题
│  title: Tech Doc Translation  │  <- 逐字段 key:value
│  description: Translate...    │
│  reward: 200                  │
│  currency: USDT               │
│  deadline: 2026-03-09         │
│  status: open                 │
└──────────────────────────────┘
```

功能完整，但丑。像 Django Admin。

### Step 2: 添加 renderer 字段

```yaml
DataType:
  id: "ta_task"
  storage_type: crdt_map
  schema:
    title:       string
    description: string
    reward:      integer
    currency:    string
    deadline:    datetime
    status:      string

  renderer:
    type: structured_card
    field_mapping:
      header: "title"
      body: "description"
      metadata:
        - { field: "reward", format: "{value} {currency}", icon: "coin" }
        - { field: "deadline", format: "relative_time", icon: "clock" }
      badge: { field: "status", source: "flow:ta:task_lifecycle" }
```

**UI 效果（Level 1 声明式）**：

```
┌──────────────────────────────────────┐
│  Tech Doc Translation        [Open]  │  <- header + badge（蓝色）
│                                      │
│  Translate 10 pages from EN to JP    │  <- body
│                                      │
│  [coin] 200 USDT    [clock] in 3d   │  <- metadata 行
└──────────────────────────────────────┘
```

产品级。不写前端代码。

---

## 3. 四层 Renderer 开发指南

### 3.1 Layer 1: Content Renderer — 消息 body

Content Renderer 决定消息 body 区域的渲染方式。在 DataType 声明的 `renderer` 字段中指定。

**声明位置**：`DataType.renderer`

**预定义类型**：

| renderer.type | 渲染效果 | 适用场景 |
|---------------|---------|---------|
| `text` | 纯文本/Markdown 气泡 | Message built-in 默认 |
| `structured_card` | 标题 + 字段行 + badge | 任务、事件、资源 |
| `media_message` | 图片/视频/音频内嵌预览 | EXT-10 Media |
| `code_block` | 语法高亮代码块 | 代码消息 |
| `document_link` | 文档标题 + 摘要 + 打开按钮 | EXT-01 Mutable / EXT-02 Collab |
| `embed` | URL 预览卡片 | 外部链接 unfurl |
| `composite` | 多个子 renderer 垂直排列 | 混合内容消息 |

**structured_card 的 field_mapping**：

```yaml
field_mapping:
  header:     string            # 字段名 -> 卡片标题
  body:       string | null     # 字段名 -> 正文文本
  metadata:                     # 元数据行（数组，从左到右排列）
    - field:   string           # 字段名
      format:  string           # 格式化模板（可选）
      icon:    string           # 图标名（可选）
  badge:                        # 状态标记
    field:     string           # 字段名
    source:    string           # "flow:{flow_id}" 时从 Flow renderer 取颜色
  thumbnail:  string | null     # 字段名 -> 缩略图（可选）
```

**示例：AgentForge 的 Agent 实例卡片**

```yaml
DataType:
  id: "af_instance"
  renderer:
    type: structured_card
    field_mapping:
      header: "agent_name"
      metadata:
        - { field: "template_id", icon: "template" }
        - { field: "last_active_at", format: "relative_time", icon: "clock" }
      badge: { field: "status", source: "flow:agent_lifecycle" }
```

```
┌──────────────────────────────────────┐
│  Review-Bot                [Active]  │  <- header + badge（绿色）
│                                      │
│  [template] code-reviewer  [clock] 2m ago │
└──────────────────────────────────────┘
```

---

### 3.2 Layer 2: Decorator — 气泡装饰

Decorator 在已有消息气泡上叠加附加信息，不改变消息本体。在 Annotation 声明的 `renderer` 字段中指定。

**声明位置**：`Annotation.renderer`

**Decorator 位置**：

| position | 位置 | 适用 |
|----------|------|------|
| `above` | 消息气泡上方 | reply_to 引用条 |
| `below` | 消息气泡下方 | reactions, thread indicator |
| `inline` | 紧跟时间戳 | "(edited)" 标记 |
| `badge` | 气泡角标 | pin 图标 |
| `overlay` | 覆盖整个气泡 | moderation redact |

**预定义类型**：

| type | 渲染效果 |
|------|---------|
| `emoji_bar` | emoji + 计数，横向排列 |
| `quote_preview` | 原消息作者 + 截断内容 |
| `text_tag` | 简短文字标签 |
| `thread_indicator` | 回复数 + 参与者头像 + 最后回复时间 |
| `tag_list` | 标签列表 |
| `redact_overlay` | 遮罩 + "消息已被隐藏" |
| `presence_dot` | 在线状态圆点 |
| `typing_indicator` | "is typing..." 动画 |

**示例：CodeViber session 状态标签**

```yaml
annotations:
  on_ref:
    cv.session_status:
      type: "Y.Map<'status', string>"
      renderer:
        position: below
        type: text_tag
        field_mapping:
          text: "status"
          color_from: "flow:cv:session_lifecycle"
        interaction:
          click: navigate_to_session
```

```
┌──────────────────────────────────────┐
│  alice: /cv:request --topic "Rust"   │
│  10:01 AM                            │
│                                      │
│  [Session: Active]                   │  <- text_tag decorator（绿色）
└──────────────────────────────────────┘
```

---

### 3.3 Layer 3: Actions — 交互按钮

Actions 在消息内提供可点击的按钮，触发 Flow state transition。按钮的可见性由 viewer 当前 Role 决定。

**声明位置**：`Flow.renderer`

**声明格式**：

```yaml
Flow:
  id: "ta:task_lifecycle"
  renderer:
    actions:
      - transition: "open -> claimed"
        label: "Claim Task"
        icon: "hand-raised"
        style: primary
        visible_to: "role:ta:worker"
        confirm: false

      - transition: "under_review -> approved"
        label: "Approve"
        icon: "check"
        style: primary
        visible_to: "role:ta:reviewer"
        confirm: true
        confirm_message: "确认批准这个提交？"

    badge:
      open:        { color: "blue",   label: "Open" }
      claimed:     { color: "yellow", label: "Claimed" }
      in_progress: { color: "orange", label: "In Progress" }
      approved:    { color: "green",  label: "Approved" }
      rejected:    { color: "red",    label: "Rejected" }
```

**交互流程**：

```
用户看到任务卡片（badge: "Open"）
  -> 用户持有 ta:worker Role -> 看到 [Claim Task] 按钮
  -> 点击 [Claim Task]
  -> Flow state: open -> claimed
  -> CRDT 同步到所有 peer
  -> 所有用户的 UI 自动更新：badge 变为 "Claimed"，按钮消失
```

**可见性规则**：只有持有对应 Role 的用户才能看到按钮。`visible_to: "role:ta:worker"` 意味着只有 Worker 看到 Claim 按钮，其他人只看到 badge。

---

### 3.4 Layer 4: Room Tab — 视图级渲染

Room Tab 在 Room 级别提供多种内容展示方式。同一份 CRDT 数据通过不同 Index + Layout 呈现不同视角。

**声明位置**：`Index.renderer`

**预定义 Layout**：

| layout | 渲染效果 | 适用场景 |
|--------|---------|---------|
| `message_list` | 时间线消息列表 | Timeline 默认 |
| `kanban` | 看板（列 = Flow states） | 任务管理 |
| `grid` | 网格布局 | 媒体图库 |
| `table` | 结构化数据表格 | 资源列表 |
| `calendar` | 日历 | 事件日程 |
| `document` | 富文本编辑器 | 协同文档 |
| `split_pane` | 左右分栏 | 代码评审 |
| `graph` | 节点-边图 | DAG 可视化 |

**示例：TaskArena 看板视图**

```yaml
indexes:
  - id: "ta:task_board"
    input: "ta_task messages in room"
    transform: "group by ta:task_lifecycle.state"
    renderer:
      as_room_tab: true
      tab_label: "Board"
      tab_icon: "columns"
      layout: kanban
      layout_config:
        columns_from: "flow:ta:task_lifecycle.states"
        card_renderer: "ta_task"
        drag_drop: true
        drag_transitions:
          "open -> claimed": { require_role: "ta:worker" }
```

**UI 效果**：

```
Room Header: [Timeline] [Board] [...]
                         ^^^^^^ 点击切换到看板视图

┌─ Open ──────┐  ┌─ Claimed ────┐  ┌─ In Review ──┐  ┌─ Approved ──┐
│             │  │              │  │              │  │             │
│ ┌─────────┐ │  │ ┌─────────┐ │  │              │  │ ┌─────────┐ │
│ │ Task A  │ │  │ │ Task B  │ │  │              │  │ │ Task D  │ │
│ │ 200 USD │ │  │ │ 150 USD │ │  │              │  │ │ 300 USD │ │
│ └─────────┘ │  │ └─────────┘ │  │              │  │ └─────────┘ │
│             │  │              │  │              │  │             │
│ ┌─────────┐ │  │              │  │              │  │             │
│ │ Task C  │ │  │              │  │              │  │             │
│ │ 100 USD │ │  │              │  │              │  │             │
│ └─────────┘ │  │              │  │              │  │             │
└─────────────┘  └──────────────┘  └──────────────┘  └─────────────┘

拖拽 Task A 从 Open 到 Claimed -> 触发 Flow transition
  -> 要求 viewer 持有 ta:worker Role
```

---

## 4. Progressive Override 实践

### 4.1 三级策略

```
Level 2 (Custom Component)  ->  最高优先级，完全自定义
         | 未注册
Level 1 (Renderer Declaration)  ->  声明式，不写前端代码
         | 无 renderer 字段
Level 0 (Schema-derived)  ->  零配置，自动生成
```

### 4.2 什么时候该升级？

| 现状 | 表现 | 行动 |
|------|------|------|
| Level 0 够用 | 开发调试阶段、内部工具、数据格式简单 | 不需要升级 |
| Level 0 太丑 | key:value 展示不直观，用户需要更好的视觉层次 | 升级到 Level 1：添加 `renderer` 字段 |
| Level 1 不够 | 需要复杂交互（拖拽、实时编辑、图表）| 升级到 Level 2：写 React 组件 |

### 4.3 混合使用

同一个 Socialware 的不同渲染位置可以独立使用不同 Level：

```
TaskArena:
  Layer 1 Content (task card)           -> Level 1 structured_card
  Layer 3 Actions (buttons)             -> Level 1 声明式
  Layer 4 Board Tab (kanban)            -> Level 1 声明式
  Layer 4 Review Panel (代码对比)       -> Level 2 自定义 React 组件

CodeViber:
  Layer 2 Decorator (session tag)       -> Level 0 自动生成
  Layer 3 Actions (accept/close)        -> Level 1 声明式
```

---

## 5. User Journey

### Journey 1: 为 TaskArena 的任务卡片配置渲染

**角色**：Socialware 开发者（编写 TaskArena）
**目标**：让任务在 Chat UI 中显示为漂亮的卡片，带状态 badge、操作按钮和看板视图

#### Step by Step

| Step | 开发者做什么 | 添加的声明 | UI 效果 |
|------|------------|----------|---------|
| 1 | 写 DataType `ta_task`（无 renderer） | schema 定义 | Level 0：key:value 列表 |
| 2 | 添加 DataType renderer | `renderer: { type: structured_card, field_mapping: {...} }` | 任务卡片：标题 + 奖励 + 截止日期 |
| 3 | 写 Flow `ta:task_lifecycle` | states + transitions | 无 UI 变化（Flow 是逻辑层） |
| 4 | 添加 Flow renderer | `renderer: { badge: {...}, actions: [...] }` | 卡片右上角出现彩色 badge；Worker 看到 [Claim] 按钮 |
| 5 | 写 Index `ta:task_board` | input + transform | 无 UI 变化（Index 是数据层） |
| 6 | 添加 Index renderer | `renderer: { as_room_tab: true, layout: kanban, ... }` | Room Header 出现 "Board" tab，看板视图可用 |

#### Before / After

**Before（只有 Step 1）**：

```
┌──────────────────────────────┐
│  ta_task                      │
│  title: EN-JP Translation     │
│  reward: 200                  │
│  currency: USDT               │
│  deadline: 2026-03-09         │
│  status: open                 │
└──────────────────────────────┘
```

**After（Step 1-6 全部完成）**：

```
Room Header: [Timeline] [Board]

Timeline 视图中：
┌──────────────────────────────────────┐
│  EN-JP Translation           [Open]  │  <- structured_card + badge
│                                      │
│  Translate 10 pages from EN to JP    │
│                                      │
│  [coin] 200 USDT    [clock] in 3d   │
│                                      │
│  [Claim Task]                        │  <- Action 按钮（仅 Worker 可见）
└──────────────────────────────────────┘

Board 视图中：
┌─ Open ──────┐  ┌─ Claimed ────┐  ┌─ Approved ──┐
│ ┌─────────┐ │  │              │  │             │
│ │ EN-JP   │ │  │              │  │             │
│ │ 200 USD │ │  │              │  │             │
│ └─────────┘ │  │              │  │             │
└─────────────┘  └──────────────┘  └─────────────┘
```

---

### Journey 2: 为 CodeViber 的 session 添加装饰器

**角色**：Socialware 开发者（编写 CodeViber）
**目标**：让 session 请求消息显示状态标签和操作按钮

#### Step by Step

| Step | 开发者做什么 | 添加的声明 | UI 效果 |
|------|------------|----------|---------|
| 1 | 写 session_lifecycle Flow（无 renderer） | states + transitions | 无 UI 变化 |
| 2 | 添加 Flow renderer badge | `badge: { pending: {color: "yellow"}, active: {color: "green"}, ... }` | session 请求消息出现状态 badge |
| 3 | 添加 Flow renderer actions | `actions: [{ transition: "pending -> active", label: "Accept", ... }]` | Mentor 看到 [Accept] 按钮 |
| 4 | 写 Annotation `cv.session_status`（无 renderer） | annotation schema | 无 UI 变化 |
| 5 | 添加 Annotation renderer | `renderer: { position: below, type: text_tag, ... }` | 消息下方出现 "Session: Active" 标签 |

#### Before / After

**Before（无 renderer）**：

```
┌──────────────────────────────────────┐
│  alice: /cv:request --topic "Rust"   │  <- 纯文本命令
│  10:01 AM                            │
└──────────────────────────────────────┘
```

**After（Step 1-5 完成）**：

```
┌──────────────────────────────────────┐
│  alice: /cv:request --topic "Rust"   │
│  10:01 AM                  [Pending] │  <- badge（黄色）
│                                      │
│  [Accept Session]   [Decline]        │  <- Actions（仅 Mentor 可见）
│                                      │
│  [Session: Pending]                  │  <- Decorator text_tag
└──────────────────────────────────────┘

Mentor 点击 [Accept Session] 后：

┌──────────────────────────────────────┐
│  alice: /cv:request --topic "Rust"   │
│  10:01 AM                  [Active]  │  <- badge（绿色）
│                                      │
│  [Session: Active]                   │  <- Decorator 自动更新
└──────────────────────────────────────┘
```

---

### Journey 3: 从 Level 0 到 Level 1 的升级之旅

**角色**：Socialware 开发者（刚开始写一个新 Socialware）
**目标**：体验 Progressive Override 的渐进式开发

#### Step by Step

| Step | 开发者做什么 | UI 效果 | 开发者感受 |
|------|------------|---------|----------|
| 1 | 写 DataType schema，不加 renderer | Level 0：key:value 列表 | "功能是对的，先跑起来" |
| 2 | 写 Flow，不加 renderer | 无 UI 变化 | "状态逻辑正确，但用户看不到状态" |
| 3 | 给 Flow 加 badge renderer | 消息出现彩色状态 badge | "用户能看到状态了，很直观" |
| 4 | 给 DataType 加 structured_card renderer | key:value 变成漂亮的卡片 | "这就是产品级了" |
| 5 | 给 Flow 加 actions renderer | 卡片上出现操作按钮 | "用户可以直接点按钮推进流程" |
| 6 | 给 Index 加 room_tab renderer | Room 中出现新的 Tab | "用户有了专属视图" |

#### 核心体验

```
开发阶段        renderer 配置          UI 质量
─────────────────────────────────────────────────
原型验证        无                     Level 0（Django Admin 级）
功能完成        + Flow badge           状态可见
产品化          + structured_card      产品级卡片
交互优化        + actions              用户可操作
视图丰富        + room_tab             多视角展示
```

**关键原则**：renderer 是可选的、渐进式的。你可以在任何阶段停下来——Level 0 的 UI 功能完整，只是不够好看。

---

## 6. Renderer 声明参考

### 6.1 Content Renderer 速查

| type | 必填字段 | 效果 |
|------|---------|------|
| `text` | -- | Markdown 渲染 |
| `structured_card` | `field_mapping.header` | 标题 + metadata + badge |
| `media_message` | `field_mapping.media_url` | 媒体内嵌预览 |
| `code_block` | `field_mapping.code`, `field_mapping.language` | 语法高亮 |
| `document_link` | `field_mapping.title`, `field_mapping.preview` | 文档卡片 |
| `embed` | `field_mapping.url` | URL 预览 |
| `composite` | `children: [renderer...]` | 垂直排列多个子 renderer |

### 6.2 Decorator 速查

| type | position | 交互 |
|------|----------|------|
| `emoji_bar` | below | click toggle, long press show who |
| `quote_preview` | above | click scroll to ref |
| `text_tag` | below / inline | click 可选操作 |
| `thread_indicator` | below | click open thread |
| `tag_list` | below | click filter |
| `redact_overlay` | overlay | 管理员点击查看原文 |
| `presence_dot` | badge | 无 |
| `typing_indicator` | below | 无 |

### 6.3 Action 声明速查

```yaml
ActionDef:
  transition:       string        # "state_a -> state_b"
  label:            string        # 按钮文字
  icon:             string | null # 图标名
  style:            enum          # primary | secondary | danger
  visible_to:       role_expr     # 角色可见性表达式
  confirm:          boolean       # 是否需要确认弹窗
  confirm_message:  string | null # 确认消息
```

### 6.4 Room Tab Layout 速查

| layout | 必填 layout_config | 效果 |
|--------|-------------------|------|
| `kanban` | `columns_from`, `card_renderer` | 看板 |
| `grid` | `source_index`, `columns` | 网格 |
| `table` | `source_index`, `columns` | 表格 |
| `calendar` | `date_field`, `title_field` | 日历 |
| `graph` | `node_index`, `edge_index` | DAG |

### 6.5 Extension -> 四层映射速查

| Extension | L1 Content | L2 Decorator | L3 Actions | L4 Room Tab |
|-----------|-----------|-------------|-----------|------------|
| EXT-01 Mutable | document_link | "(edited)" tag | [Edit] | version history |
| EXT-02 Collab | document_link | collaborator avatars | [Join Edit] | document editor |
| EXT-03 Reactions | -- | emoji_bar | toggle | -- |
| EXT-04 Reply To | -- | quote_preview | -- | -- |
| EXT-05 Cross-Room | -- | cross_room card | [Jump] | -- |
| EXT-06 Channels | -- | #tag badges | -- | sidebar |
| EXT-07 Moderation | -- | redact overlay | [Redact][Pin] | -- |
| EXT-08 Read Receipts | -- | read indicator | -- | -- |
| EXT-09 Presence | -- | typing indicator | -- | online users |
| EXT-10 Media | media_message | -- | -- | gallery |
| EXT-11 Threads | -- | thread indicator | -- | thread panel |
| EXT-12 Drafts | -- | -- | -- | -- |
| EXT-13 Profile | -- | avatar + name | -- | profile card |
| EXT-14 Watch | -- | -- | -- | -- |
| EXT-15 Command | command_badge | command_result | -- | -- |

---

## 变更日志

| 版本 | 日期 | 变更 |
|------|------|------|
| 0.1 | 2026-03-06 | 初始版本。快速开始、四层开发指南、Progressive Override 实践、3 个 User Journey、声明参考 |
