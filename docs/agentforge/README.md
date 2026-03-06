# AgentForge 技术文档

AgentForge 是 ezagent 平台的 **Agent 生命周期管理器**。它通过 Adapter 模式将外部 AI 能力（Claude Code、Gemini CLI 等）桥接到 ezagent 协议中，使 Agent 成为与人类完全平等的协作参与者——拥有 Identity、承担 Role、加入 Room、发送 Message、履行 Commitment。

---

## 文档导航

| 文档 | 说明 | 适合读者 |
|------|------|----------|
| [architecture.md](architecture.md) | 架构设计：模块关系、数据流、Hook Pipeline 对接 | 开发者 |
| [skill-socialware-creator.md](skill-socialware-creator.md) | `/socialware-creator` skill 设计规格 | AI / Skill 维护者 |
| [skill-agentforge.md](skill-agentforge.md) | `/agentforge` skill 设计规格（8 个命令） | AI / Skill 维护者 |
| [adapter-protocol.md](adapter-protocol.md) | Adapter Protocol 开发指南 | Adapter 开发者 |
| [template-guide.md](template-guide.md) | Agent 模板编写指南 | Socialware 开发者 |
| [simulation.md](simulation.md) | 模拟交互规范（Room 文件格式） | Skill 维护者 |

---

## 与现有文档的关系

| 现有文档 | 回答什么 | 本目录文档 | 回答什么 |
|---------|---------|-----------|---------|
| [agentforge-prd.md](../socialware/agentforge-prd.md) | 做什么（功能定义） | 本目录全部 | 怎么做（技术实现） |
| [agentforge-user-journey.md](../socialware/agentforge-user-journey.md) | 用户体验什么 | [simulation.md](simulation.md) | 如何模拟体验 |
| [socialware-spec.md](../specs/socialware-spec.md) | 四原语规范 | [skill-socialware-creator.md](skill-socialware-creator.md) | 如何引导定义四原语 |

---

## 快速开始

在 Claude Code 中使用 `/agentforge` 命令即可管理 Agent：

```bash
# 查看可用模板
/agentforge templates

# 创建一个 Code Review Agent
/agentforge spawn --template code-reviewer --name "review-bot"

# 查看当前 Agent 列表
/agentforge list

# 销毁 Agent
/agentforge destroy --name "review-bot"
```

如需从零创建一个新 Socialware（包含自定义 Agent 模板），使用 `/socialware-creator` 引导式流程。

---

## 代码位置

- **Python 实现**：`ezagent/socialware/agent-forge/src/`
- **预置模板**：`ezagent/socialware/agent-forge/templates/`
- **Agent 实例配置**：`ezagent/socialware/agent-forge/agents/`（运行时生成）
- **Hook 实现**：`ezagent/socialware/agent-forge/hooks/`
- **Skill 文件**：`.claude/skills/agentforge.md`、`.claude/skills/socialware-creator.md`
