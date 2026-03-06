# /socialware-creator Skill 设计规格

---

## 1. Skill 定位

`/socialware-creator` 是 Claude Code 的**元 skill**——它不直接创建 Agent，而是引导 AI 和开发者从零设计一个完整的 Socialware（可编程组织模式）。

- **Skill 文件**：`.claude/skills/socialware-creator.md`
- **目标用户**：Socialware Developer（想创建新的组织级协作模式的开发者）
- **产出**：一整套 Socialware 定义文件，包含 PRD、manifest、Agent 模板和模拟交互

### 与 /agentforge 的关系

```
/socialware-creator（元 skill）
    │
    ├── 输出 Socialware 定义（manifest + templates + PRD）
    └── 输出该 Socialware 的 /agentforge skill
            │
            └── 用户后续用 /agentforge 管理 Agent 生命周期
```

---

## 2. 四步引导流程

### Step 1: 理解需求

**AI 提问**：
> "你的 Socialware 要解决什么问题？服务哪些角色？"

**收集信息**：

| 项目 | 说明 | 示例 |
|------|------|------|
| Problem statement | 这个 Socialware 解决什么组织级挑战 | "跨团队代码协作缺乏结构化流程" |
| Target users | 人类参与者和 AI Agent 分别是谁 | 人类：导师、学员；Agent：@mentor-bot |
| Success criteria | 如何判断 Socialware 运行成功 | "学员提交的代码通过审查率 > 80%" |

**输出**：需求摘要文本（用于后续步骤）

---

### Step 2: 定义四原语

逐一引导开发者定义 Socialware 的四个原语：

#### Role（角色）

**AI 提问**：
> "谁参与？各自能做什么？"

**输入**：角色列表、权限、Agent 偏好

**输出格式**：

```toml
[[roles]]
id = "{ns}:{role-name}"
name = "角色显示名"
permissions = ["action1", "action2"]
prefer = "agent_preferred"  # agent | human | agent_preferred | human_preferred
```

#### Arena（边界）

**AI 提问**：
> "边界是什么？哪些是 internal/external？"

**输入**：内部 content_type 列表、外部接口定义

**输出**：Arena 边界声明

#### Commitment（承诺）

**AI 提问**：
> "参与者之间有什么承诺和 SLA？"

**输入**：角色间承诺关系、SLA 参数、违约后果

**输出**：Commitment 声明列表

#### Flow（状态流转）

**AI 提问**：
> "状态如何流转？"

**输入**：状态列表、转换触发条件、自动/手动标记

**输出格式**：

```
state_a ──[trigger / guard]──> state_b
```

---

### Step 3: 定义 Agent 角色

**AI 提问**：
> "需要哪些 Agent？每个 Agent 的职责是什么？"

为每个 Agent 收集：

| 项目 | 说明 |
|------|------|
| 名称 | Agent 的 `@name` 标识 |
| 角色映射 | 对应的 Socialware Role ID |
| Adapter 类型 | 默认 `claude-code` |
| 模板配置 | model、allowed_tools、max_tokens |
| 生命周期 | idle_timeout、auto_wake_on_mention |
| soul.md 内容 | Agent 的性格、职责、行为准则 |

**输出**：每个 Agent 的模板 TOML 文件内容

---

### Step 4: 模拟交互

在 Room 文件中模拟一轮完整对话，验证 Socialware 设计的可行性：

1. 用户发起操作
2. Socialware 处理（按需 spawn Agent）
3. Agent 响应并协作
4. 工作流完成

**输出**：`rooms/{name}-hq.md` 模拟 Room 文件

---

## 3. 产出文件清单

完成四步引导后，生成以下文件：

```
docs/socialware/{name}-prd.md              # PRD 文档
docs/socialware/{name}-user-journey.md     # User Journey 文档
ezagent/socialware/{name}/
  ├── manifest.toml                         # Socialware 声明
  ├── templates/                            # Agent 模板
  │   ├── {role-a}.toml
  │   └── {role-b}.toml
  └── agents/                               # Agent 实例配置（初始为空）
.claude/skills/{name}.md                    # 该 Socialware 的 AgentForge skill
rooms/{name}-hq.md                          # 模拟 Room 交互记录
```

### manifest.toml 模板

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
# Socialware 专属命令

[dependencies]
extensions = []
socialware = ["agent-forge"]  # 大多数 Socialware 依赖 AgentForge

[policy]
# Socialware 专属策略
```

### Agent 模板 TOML 格式

```toml
id = "{role-name}"
name = "{Role Display Name}"
adapter = "claude-code"
default_role = "{ns}:{role}"
description = "Agent 职责描述"
soul_template = """# {Role Name}

You are a {role description} working in the {Socialware name} system.

## Your Responsibilities
- ...

## Interaction Guidelines
- ...
"""

[config]
model = "sonnet"
allowed_tools = ["Read", "Search"]
max_tokens = 4096
```

---

## 4. 现有 Socialware 参考

创建新 Socialware 时，可参考以下已有实例：

| Socialware | PRD 文件 | 用途 |
|-----------|---------|------|
| AgentForge | `docs/socialware/agentforge-prd.md` | Agent 生命周期管理 |
| TaskArena | `docs/socialware/taskarena-prd.md` | 任务分配与审核 |
| CodeViber | `docs/socialware/codeviber-prd.md` | 协作编码会话 |
| EventWeaver | `docs/socialware/eventweaver-prd.md` | 事件驱动自动化 |
| ResPool | `docs/socialware/respool-prd.md` | 资源配给管理 |
