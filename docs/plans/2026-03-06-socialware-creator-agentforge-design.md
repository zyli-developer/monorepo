# /socialware-creator + /agentforge Skill & Code 设计文档

> **日期**：2026-03-06
> **状态**：Approved
> **分支**：feat/agentforge-ext-render-prd

---

## 1. 背景

根据 AgentForge PRD（`docs/socialware/agentforge-prd.md`）和系统架构图分析，需要实现：

1. `/socialware-creator` — Claude Code 元 skill，引导 AI 创建 Socialware
2. `/agentforge` — Claude Code skill + 全量代码实现，管理 Agent 完整生命周期
3. `docs/agentforge/` — 技术文档目录

三层用户关系：

```
Socialware Developer
  └─ /socialware-creator → 引导定义四原语 → 产出 PRD + 配置 + AgentForge skill

Socialware User (App Developer)
  └─ /agentforge 或生成的 skill → spawn Agent → 在 Room 中交互

Socialware-app User (终端用户)
  └─ @agent → 直接与 Agent 对话完成任务
```

---

## 2. 产出物总览

| 产出物 | 类型 | 位置 |
|--------|------|------|
| `/socialware-creator` | Claude Code skill | `.claude/skills/socialware-creator.md` |
| `/agentforge` | Claude Code skill | `.claude/skills/agentforge.md` |
| AgentForge 代码 | Python 全量实现 | `ezagent/socialware/agent-forge/` |
| 技术文档 | 7 份文档 | `docs/agentforge/` |

---

## 3. /socialware-creator skill

### 3.1 定位

Claude Code skill（`.claude/skills/socialware-creator.md`）。元 skill，教 AI 如何引导开发者创建一个完整的 Socialware。

### 3.2 引导流程

```
Step 1: 理解需求
  "你的 Socialware 要解决什么问题？服务哪些角色？"

Step 2: 定义四原语
  Role:       谁参与？各自能做什么？
  Arena:      边界是什么？哪些是 internal/external？
  Commitment: 参与者之间有什么承诺和 SLA？
  Flow:       状态如何流转？

Step 3: 定义 Agent 角色
  需要哪些 Agent？（如 @creator, @monitor, @cleaner）
  每个 Agent 的职责、Adapter 类型、模板配置

Step 4: 模拟交互
  在 Room 文件中模拟一轮完整对话：
  用户 -> Socialware -> Agent spawn -> Agent 响应
```

### 3.3 产出物

```
docs/socialware/{name}-prd.md          # PRD 文档
docs/socialware/{name}-user-journey.md # User Journey
ezagent/socialware/{name}/
  ├── manifest.toml                     # Socialware 声明
  ├── templates/                        # Agent 模板
  │   ├── {role-a}.toml
  │   └── {role-b}.toml
  └── agents/                           # 示例 Agent 配置
      └── {agent-name}/
          ├── config.toml
          └── soul.md
.claude/skills/{name}.md               # 该 Socialware 的 AgentForge skill
rooms/{name}-hq.md                     # 模拟 Room 交互记录
```

---

## 4. /agentforge skill + 代码实现

### 4.1 Skill 定位

Claude Code skill（`.claude/skills/agentforge.md`）。独立 skill，用户直接调用来管理 Agent 的完整生命周期。

### 4.2 Skill 命令

| 命令 | 功能 | 对应 PRD |
|------|------|---------|
| `/agentforge spawn --template X --name Y` | 创建 Agent 实例 | PRD §7 /af:spawn |
| `/agentforge destroy --name Y` | 销毁 Agent 实例 | PRD §7 /af:destroy |
| `/agentforge list` | 列出 Agent 实例 | PRD §7 /af:list |
| `/agentforge wake --name Y` | 手动唤醒 Agent | PRD §7 /af:wake |
| `/agentforge sleep --name Y` | 手动休眠 Agent | PRD §7 /af:sleep |
| `/agentforge config --name Y --key K --value V` | 修改 Agent 配置 | PRD §7 /af:config |
| `/agentforge templates` | 列出可用模板 | PRD §7 /af:templates |
| `/agentforge register-template` | 注册新模板 | PRD §7 /af:register-template |

Skill 调用后 AI 执行：生成/修改配置文件 + 模拟 Room 交互。

### 4.3 代码目录结构

```
ezagent/socialware/agent-forge/
├── manifest.toml                    # Socialware 声明

├── src/                             # Python 实现
│   ├── __init__.py
│   ├── core.py                      # AgentForge 主类
│   ├── template_registry.py         # 模板注册与发现
│   ├── instance_manager.py          # Agent 实例 CRUD + 状态管理
│   ├── lifecycle.py                 # 生命周期 Flow
│   ├── resource_guard.py            # 资源控制（并发/预算/沙箱）
│   ├── context_builder.py           # Conversation Segment 构建
│   ├── cooperation.py               # 协作编排（Pipeline/Ensemble）
│   ├── role_matching.py             # Role-based Agent Matching
│   └── adapters/
│       ├── __init__.py
│       ├── protocol.py              # AgentAdapter Protocol 定义
│       ├── claude_code.py           # ClaudeCodeAdapter
│       └── base.py                  # BaseAdapter 公共逻辑

├── templates/                       # 预置 Agent 模板
│   ├── code-reviewer.toml
│   ├── task-worker.toml
│   └── security-auditor.toml

├── agents/                          # Agent 实例配置（运行时生成）

├── hooks/                           # Hook 实现
│   ├── on_command.py                # af.on_command [p110]
│   ├── on_mention.py                # af.on_mention [p105]
│   ├── auto_wake.py                 # af.auto_wake [p104]
│   ├── idle_check.py                # af.idle_check [p100]
│   └── resource_guard.py            # af.resource_guard [p101]

└── tests/
    ├── test_template_registry.py
    ├── test_instance_manager.py
    ├── test_lifecycle.py
    ├── test_context_builder.py
    ├── test_resource_guard.py
    ├── test_cooperation.py
    └── test_adapters.py
```

### 4.4 模块职责

| 模块 | PRD 对应 | 核心功能 |
|------|---------|---------|
| **template_registry** | §5.1 | 模板 CRUD、schema 验证、模板发现 |
| **instance_manager** | §5.1 af_instance | Agent 实例创建/销毁、State Cache 管理、Identity 创建 |
| **lifecycle** | §4.4 | Flow state machine：CREATED->ACTIVE<->SLEEPING->DESTROYED |
| **resource_guard** | §9 | 并发限制、API 预算、沙箱路径检查 |
| **context_builder** | §4.3 | Conversation Segment 三层构建：Thread->Reply chain->Channel 近期 |
| **cooperation** | §10 | Pipeline 模式（串联 Agent）、Ensemble 模式（并联） |
| **role_matching** | §10.4 | role_staffing 配置读取、auto_spawn、模板匹配 |
| **adapters/protocol** | §4.2 | AgentAdapter Protocol：handle_message + handle_tool_result + capabilities |
| **adapters/claude_code** | §4.2 | ClaudeCodeAdapter：调用 Anthropic API、流式输出、工具调用 |

### 4.5 Hook 对应

| Hook | Phase | Priority | Trigger | 实现文件 |
|------|-------|----------|---------|---------|
| af.on_command | after_write | 110 | `ext.command.ns == 'af'` | hooks/on_command.py |
| af.on_mention | after_write | 105 | `timeline_index.insert` + body 含 @agent | hooks/on_mention.py |
| af.auto_wake | after_write | 104 | Agent SLEEPING + @mention | hooks/auto_wake.py |
| af.idle_check | periodic | 100 | 每 5 分钟 | hooks/idle_check.py |
| af.resource_guard | pre_send | 101 | af 相关操作 | hooks/resource_guard.py |

### 4.6 模拟交互（方案 B）

在 Claude Code 中调用 `/agentforge spawn` 时：

1. 生成 Agent 配置文件（config.toml + soul.md）
2. 在 `rooms/` 下创建/追加模拟 Room Markdown 文件
3. AI 扮演 Agent 角色进行一轮示范对话
4. 用户可以继续在模拟 Room 中与"Agent"交互

Room 文件格式：

```markdown
# Room: respool-user-id-hq

## Members
- @alice (rp:consumer)
- @creator (af:agent, rp:provider)
- @monitor (af:agent, rp:auditor)

## Timeline

### [10:01] @alice
/af:spawn --template resource-creator --name "creator"

### [10:01] @agentforge (system)
> Agent @creator spawned successfully. Template: resource-creator, Status: ACTIVE

### [10:02] @creator
我已经启动了。需要你的登陆认证：https://console.example.com/login
当前可用资源：ECS (2U4G/4U8G/8U16G), RDS (MySQL/PostgreSQL)

### [10:03] @alice
@creator 请帮我创建一个 2U4G 的 ECS

### [10:03] @creator
正在创建 ECS 实例...
- 规格：2U4G (2 vCPU, 4GB RAM)
- 区域：cn-hangzhou
- 预计 30 秒完成
```

---

## 5. docs/agentforge/ 文档目录

### 5.1 目录结构

```
docs/agentforge/
├── README.md                        # AgentForge 功能总览与导航
├── architecture.md                  # 架构设计（模块关系、数据流）
├── skill-socialware-creator.md      # /socialware-creator skill 设计规格
├── skill-agentforge.md              # /agentforge skill 设计规格
├── adapter-protocol.md              # Adapter Protocol 开发指南
├── template-guide.md                # Agent 模板编写指南
└── simulation.md                    # 模拟交互规范
```

### 5.2 各文档职责

| 文档 | 内容 | 读者 |
|------|------|------|
| **README.md** | 全局导航：产出物关系、快速入口 | 所有人 |
| **architecture.md** | 模块划分、依赖关系、Hook Pipeline 对接、数据流图 | 开发者 |
| **skill-socialware-creator.md** | 引导流程、四原语模板、产出物清单 | AI / Skill 维护者 |
| **skill-agentforge.md** | 命令列表、输入输出、模拟交互规范 | AI / Skill 维护者 |
| **adapter-protocol.md** | AgentAdapter Protocol 接口、Message/Context/Chunk、示例 | Adapter 开发者 |
| **template-guide.md** | toml 格式、soul.md 编写、预置模板 | Socialware 开发者 |
| **simulation.md** | Room 文件格式、消息序列格式、AI 角色扮演规则 | Skill 维护者 |

### 5.3 与现有文档的关系

| 现有文档 | 回答 | 新文档 | 回答 |
|---------|------|--------|------|
| agentforge-prd.md | 做什么（功能定义） | docs/agentforge/ | 怎么做（技术实现） |
| agentforge-user-journey.md | 用户体验什么 | simulation.md | 如何模拟体验 |
| socialware-spec.md | 四原语规范 | skill-socialware-creator.md | 如何引导定义四原语 |

---

## 6. 设计原则

1. **Skill 即文档**：skill 文件本身是 AI 的行为指南，不是可执行代码
2. **代码即 PRD**：AgentForge 代码严格对应 PRD 中的每个模块和 Hook
3. **模拟即验证**：方案 B 的模拟交互既是演示工具，也是验收手段
4. **渐进可用**：即使 Engine 未完成，skill + 模拟交互已经可以使用
5. **与 /skill-creator 同构**：/socialware-creator 的模式参考 /skill-creator

---

## 7. 依赖

| 依赖 | 状态 | 影响 |
|------|------|------|
| ezagent Engine (Hook Pipeline) | Phase 1 进行中 | 代码可先写，Hook 注册需要 Engine API |
| PyO3 bindings | Phase 0 已验证 | Adapter 通过 Python API 调用 Engine |
| EXT-01 Mutable Content | Phase 2 计划 | 流式输出依赖 Mutable |
| EXT-09 Presence | Phase 2 计划 | typing indicator 依赖 Presence |
| EXT-13 Profile | Phase 2 计划 | Agent Profile 显示 |
| EXT-15 Command | Phase 2 计划 | /af:* 命令注册 |
