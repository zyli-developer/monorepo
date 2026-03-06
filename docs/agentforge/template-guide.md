# Agent 模板编写指南

---

## 1. 概述

Agent 模板是 AgentForge 创建 Agent 实例的蓝图。模板定义了 Agent 的 Adapter 类型、模型配置、默认角色和性格（soul_template）。模板以 TOML 格式存储在 `ezagent/socialware/agent-forge/templates/` 目录下。

---

## 2. TOML 格式参考

### 完整字段列表

```toml
# 模板 ID（全局唯一，用于 /agentforge spawn --template <id>）
id = "my-agent"

# 人类可读名称
name = "My Agent"

# Adapter 类型（决定 Agent 使用哪个 AI 后端）
adapter = "claude-code"    # "claude-code" | "gemini" | "custom"

# 默认 Socialware Role（Agent spawn 后自动赋予的角色）
default_role = "af:agent"

# 模板描述（在 /agentforge templates 中显示）
description = "Description of what this agent does."

# Agent 性格模板（生成 soul.md 的内容）
soul_template = """# Agent Name

You are a ... working in the ezagent collaborative platform.

## Your Responsibilities
- ...

## Interaction Guidelines
- ...
"""

# Adapter 默认配置
[config]
model = "sonnet"                                    # 模型名称
allowed_tools = ["Read", "Search"]                  # 允许使用的工具列表
max_tokens = 4096                                   # 最大输出 token 数
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `id` | string | 是 | 模板 ID，用于 spawn 命令引用 |
| `name` | string | 是 | 显示名称 |
| `adapter` | string | 是 | Adapter 类型标识 |
| `default_role` | string | 否 | 默认角色，缺省为 `af:agent` |
| `description` | string | 否 | 模板描述文本 |
| `soul_template` | string | 否 | System Prompt 模板内容 |
| `config.model` | string | 否 | AI 模型名称 |
| `config.allowed_tools` | [string] | 否 | 工具白名单 |
| `config.max_tokens` | integer | 否 | 最大输出 token |

---

## 3. soul_template 编写指南

`soul_template` 是 Agent 的核心性格定义，生成为 Agent 实例的 `soul.md` 文件，用作 System Prompt。

### 结构建议

```markdown
# {Agent Name}

{一句话定位：你是谁，在做什么}

## Your Responsibilities
- {核心职责 1}
- {核心职责 2}
- {核心职责 3}

## Interaction Guidelines
- {行为准则 1}
- {行为准则 2}
- {行为准则 3}
```

### 编写原则

1. **角色明确**：第一行说清 Agent 是谁、在哪个平台工作
2. **职责具体**：列出 3-5 条可执行的具体职责，避免笼统描述
3. **行为约束**：定义 Agent 遇到边界情况时的行为（不确定时怎么做、出错时怎么做）
4. **格式规范**：定义输出格式要求（如严重等级排序、是否需要代码示例）
5. **不泄露秘密**：如果 Agent 会接触敏感数据，明确禁止泄露

### 常用片段

**请求澄清**：
```markdown
- If unsure, ask for clarification rather than guessing
```

**安全相关**：
```markdown
- Never expose or log actual secrets found during audit
- When unsure about severity, err on the side of caution
```

**输出格式**：
```markdown
## Response Format
- Start with a brief summary (1-2 sentences)
- List issues by severity: Critical > Warning > Info
- End with an overall recommendation: Approve / Request Changes / Needs Discussion
```

---

## 4. config 配置选项

`[config]` 部分定义 Adapter 的默认配置参数：

### 通用选项

| 选项 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `model` | string | `"sonnet"` | AI 模型标识 |
| `max_tokens` | integer | `4096` | 单次响应的最大 token 数 |

### Claude Code Adapter 选项

| 选项 | 类型 | 说明 |
|------|------|------|
| `allowed_tools` | [string] | 允许使用的工具。可选值：`Read`、`Write`、`Edit`、`Search`、`Bash`、`Bash(read-only)` |
| `api_key` | string | Anthropic API Key（通常从环境变量注入，不写在模板中） |

### 工具权限设计

根据 Agent 的职责选择合适的工具集：

| 场景 | 建议工具 | 原因 |
|------|---------|------|
| 代码审查 | `Read`, `Search`, `Bash(read-only)` | 只需读取和搜索，不修改文件 |
| 任务执行 | `Read`, `Write`, `Edit`, `Bash`, `Search` | 需要完整的读写和执行能力 |
| 安全审计 | `Read`, `Search`, `Bash(read-only)` | 只需分析代码，不做修改 |

---

## 5. 预置模板示例

### code-reviewer

```toml
id = "code-reviewer"
name = "Code Reviewer"
adapter = "claude-code"
default_role = "af:agent"
soul_template = """# Code Reviewer

You are a code reviewer working in the ezagent collaborative platform.

## Behavior Guidelines
- Focus on code quality, security vulnerabilities, and best practices
- Be concise and actionable in your feedback
- If unsure, ask for clarification rather than guessing
"""
description = "Automated code review agent for PR quality and security checks."

[config]
model = "sonnet"
allowed_tools = ["Read", "Search", "Bash(read-only)"]
max_tokens = 4096
```

### task-worker

```toml
id = "task-worker"
name = "Task Worker"
adapter = "claude-code"
default_role = "af:agent"
soul_template = """# Task Worker

You are a task execution agent working in the ezagent collaborative platform.

## Your Responsibilities
- Execute assigned tasks thoroughly and accurately
- Break complex tasks into manageable steps
- Report progress and blockers promptly
- Deliver complete, tested results

## Interaction Guidelines
- Acknowledge task assignments immediately
- Ask clarifying questions before starting if requirements are ambiguous
- Provide status updates at meaningful milestones
- Submit work with a summary of what was done and any follow-up items
"""
description = "General-purpose task execution agent for assigned work items."

[config]
model = "sonnet"
allowed_tools = ["Read", "Write", "Edit", "Bash", "Search"]
max_tokens = 8192
```

### security-auditor

```toml
id = "security-auditor"
name = "Security Auditor"
adapter = "claude-code"
default_role = "af:agent"
soul_template = """# Security Auditor

You are a security analysis agent working in the ezagent collaborative platform.

## Your Responsibilities
- Analyze code for security vulnerabilities (OWASP Top 10)
- Review authentication and authorization logic
- Check for injection risks (SQL, command, XSS)
- Verify secrets management and data handling practices
- Assess dependency security (known CVEs)

## Interaction Guidelines
- Prioritize findings by severity: Critical > High > Medium > Low
- Provide specific file paths and line numbers for each finding
- Include remediation suggestions with code examples
- Never expose or log actual secrets found during audit
- When unsure about severity, err on the side of caution
"""
description = "Security vulnerability analysis agent for code audit and compliance checks."

[config]
model = "sonnet"
allowed_tools = ["Read", "Search", "Bash(read-only)"]
max_tokens = 8192
```

---

## 6. 注册自定义模板

### 方法一：通过 /agentforge 命令

1. 编写模板 TOML 文件（如 `my-template.toml`）
2. 运行命令：
   ```
   /agentforge register-template --id "my-agent" --adapter "claude-code" --config "./my-template.toml"
   ```
3. AgentForge 将模板复制到 `templates/` 目录并注册

### 方法二：直接放置文件

1. 将 TOML 文件放到 `ezagent/socialware/agent-forge/templates/` 目录
2. 文件名应与 `id` 一致：`{id}.toml`
3. AgentForge 启动时会自动扫描并加载该目录下的所有 `.toml` 文件

### 加载机制

`TemplateRegistry.load_from_dir()` 在初始化时扫描 `templates/` 目录：

```python
def load_from_dir(self) -> None:
    for path in self._templates_dir.glob("*.toml"):
        with open(path, "rb") as f:
            data = tomllib.load(f)
        template = AgentTemplate(
            id=data["id"],
            name=data["name"],
            adapter=data["adapter"],
            config=data.get("config", {}),
            default_role=data.get("default_role", "af:agent"),
            soul_template=data.get("soul_template", ""),
            description=data.get("description", ""),
        )
        self._templates[template.id] = template
```

模板 ID 冲突时，`register()` 方法会抛出 `ValueError`。
