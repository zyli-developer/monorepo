# AgentForge User Journey + Ext-Render PRD 设计文档

> **日期**：2026-03-06
> **状态**：Approved
> **产出物**：两份文档的结构设计和内容大纲

---

## 1. 背景

AgentForge 已有完整 PRD（`docs/socialware/agentforge-prd.md`），包含四原语映射、Adapter Protocol、Lifecycle Flow、Commands、资源控制。**但缺少 User Journey**——端到端的用户交互旅程。

Ext-Render 已有架构规范（`docs/products/chat-ui-spec.md`），定义了四层渲染模型、Progressive Override、Widget SDK。**但缺少面向 Socialware 开发者的 PRD 和 User Journey。**

---

## 2. 产出物

### 2.1 AgentForge User Journey

**文件**：在 `docs/socialware/agentforge-prd.md` 的 §2（使用场景）之后，新增 §2.5 User Journey 章节。

**方式**：以现有 4 个场景为骨架，每个场景扩展为完整 User Journey。

**按场景组织**，每个 Journey 包含：

- 消息序列图（谁发了什么 content_type，按时间线）
- 状态转换（Agent Lifecycle Flow 的具体 transition）
- UI 交互点（用户在 Chat UI 中看到什么、点了什么）
- Hook 触发链（哪些 Hook 在什么时候被触发）

#### 四个 Journey

| # | 场景 | Journey 主线 | 关键交互点 |
|---|------|-------------|-----------|
| J1 | 创建 Code Review Agent | Operator 输入 `/af:spawn` -> 系统创建 Identity -> Agent 加入 Room -> Profile 卡片出现 | 命令自动补全、spawn 成功通知、Agent Profile 渲染 |
| J2 | Agent 处理 @mention 消息 | Collaborator @mention Agent -> Conversation Segment 构建 -> Adapter 调用 -> 流式输出 -> Mutable Content 实时更新 | @mention 自动补全、Agent "typing..." 状态、流式消息渲染 |
| J3 | Agent 休眠与自动唤醒 | idle_timeout -> SLEEPING -> 有人 @mention -> auto_wake -> ACTIVE -> 正常处理 | Agent 状态标识变化（active -> sleeping -> active）、唤醒延迟体验 |
| J4 | 多 Agent Pipeline | Task 状态流转 -> Flow transition 自动触发 -> AgentForge 分配给下一个 Agent -> 串联完成 | Pipeline 可视化、自动分配通知、Flow badge 变化 |

#### 每个 Journey 的模板结构

```
### Journey N: {标题}

**触发**：{用户做了什么}
**前置条件**：{Room 中启用了什么、用户持有什么 Role}

#### 消息序列

| # | 发送者 | content_type | body 摘要 | Hook 触发 |
|---|--------|-------------|-----------|----------|
| 1 | Operator | ext.command | /af:spawn --template ... | af.on_command |
| 2 | System | af:instance.spawn | {agent_name, template_id} | -- |
| ... | | | | |

#### 状态转换图

{Flow state diagram for this specific journey}

#### 用户看到什么

{关键 UI 节点的描述：消息气泡、状态 badge、通知等}
```

### 2.2 Ext-Render PRD

**文件**：`docs/products/ext-render-prd.md`（新文档）

**定位**：面向 Socialware 开发者的产品文档。回答核心问题："我写了一个 Socialware，如何让它在 Chat UI 中好看？"

**不重复** chat-ui-spec 中的架构定义，而是以开发者视角串联。

#### 文档结构

| 章节 | 内容 | 对应 chat-ui-spec |
|------|------|------------------|
| S1 概述 | 产品定位、核心概念（renderer 字段、Progressive Override）、与 chat-ui-spec 的关系 | S1-S2 的开发者摘要 |
| S2 快速开始 | 一个最小示例：从零声明 renderer 到 UI 渲染出来 | 无（新内容） |
| S3 四层 Renderer 开发指南 | 逐层讲解开发者怎么写 renderer 声明，每层一个具体例子 | S3-S6 的开发者视角重组 |
| S4 Progressive Override 实践 | Level 0 -> Level 1 的渐进式开发路径，什么时候该升级 | S7 的实践指南 |
| S5 User Journey | 按场景组织的端到端旅程 | 无（新内容） |
| S6 Renderer 声明参考 | 所有预定义 renderer type 的速查表 | S3.3, S4.4, S5.3, S6.4 的汇总 |

#### User Journey（3 个场景）

| # | 场景 | 主线 | 覆盖的 Layer |
|---|------|------|-------------|
| J1 | 为 TaskArena 的任务卡片配置渲染 | DataType renderer（structured_card）+ Flow renderer（badge + actions）+ Index renderer（kanban tab） | L1 + L3 + L4 |
| J2 | 为 CodeViber 的 session 添加装饰器 | Annotation renderer（session 状态标签）+ Flow renderer（accept/close 按钮） | L2 + L3 |
| J3 | 从 Level 0 到 Level 1 的升级之旅 | 开发者先用零配置看到自动生成的 UI -> 不满意 -> 加 renderer 声明 -> 产品级效果 | Progressive Override |

#### 每个 Journey 的模板结构

```
### Journey N: {标题}

**角色**：Socialware 开发者
**目标**：{想达到什么 UI 效果}

#### Step by Step

| Step | 开发者做什么 | 声明/代码 | UI 效果 |
|------|------------|----------|---------|
| 1 | 写 DataType 声明（无 renderer） | yaml snippet | Level 0 自动生成的 key:value 卡片 |
| 2 | 添加 renderer 字段 | yaml snippet | Level 1 structured_card |
| ... | | | |

#### Before / After

{Level 0 vs Level 1 的 UI 对比描述}
```

---

## 3. 设计原则

1. **增量式补充**：不破坏现有文档结构，AgentForge 在现有 PRD 上追加，Ext-Render 新建独立文档
2. **场景驱动**：所有 Journey 以具体场景为入口，不按角色或功能模块组织
3. **消息序列是核心**：ezagent 中一切通过 Message 表达，Journey 必须明确每步的 content_type 和 Hook 触发
4. **UI 交互点显式化**：每个 Journey 标注用户在 Chat UI 中看到什么、能点什么
5. **不引入新概念**：所有内容必须能追溯到现有 spec 中的定义

---

## 4. 依赖的现有文档

| 文档 | 依赖关系 |
|------|---------|
| `docs/socialware/agentforge-prd.md` | AgentForge Journey 的基础，在其上追加 |
| `docs/products/chat-ui-spec.md` | Ext-Render PRD 引用的架构规范 |
| `docs/specs/bus-spec.md` S3.5.2 | renderer 声明字段的协议定义 |
| `docs/specs/extensions-spec.md` | Extension -> renderer 映射关系 |
| `docs/specs/socialware-spec.md` | 四原语定义、SocialwareContext |
| `docs/socialware/taskarena-prd.md` | Ext-Render J1 的具体案例来源 |
| `docs/socialware/codeviber-prd.md` | Ext-Render J2 的具体案例来源 |
