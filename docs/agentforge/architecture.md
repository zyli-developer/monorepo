# AgentForge 架构设计

---

## 1. 模块依赖关系

```
AgentForge (core.py)
  ├── TemplateRegistry         # 模板注册与发现
  ├── InstanceManager          # Agent 实例 CRUD + 状态管理
  │     └── AgentLifecycle     # 生命周期状态机
  ├── ResourceGuard            # 资源控制（并发/预算/沙箱）
  ├── ContextBuilder           # Conversation Segment 构建
  ├── CooperationEngine        # 协作编排（Pipeline/Ensemble）
  └── RoleMatcher              # Role-based Agent Matching
```

### 模块职责

| 模块 | 文件 | PRD 对应 | 核心功能 |
|------|------|---------|---------|
| `core.py` | 主入口 | — | 组装所有子模块，提供统一 API |
| `template_registry.py` | 模板注册 | PRD §5.1 | 模板 CRUD、TOML 加载、schema 验证 |
| `instance_manager.py` | 实例管理 | PRD §5.1 af_instance | Agent 实例创建/销毁、State Cache 管理 |
| `lifecycle.py` | 生命周期 | PRD §4.4 | Flow 状态机：CREATED -> ACTIVE <-> SLEEPING -> DESTROYED |
| `resource_guard.py` | 资源控制 | PRD §9 | 全局 Agent 数限制、并发限制、API 预算、沙箱路径检查 |
| `context_builder.py` | 上下文构建 | PRD §4.3 | Conversation Segment 三层构建 |
| `cooperation.py` | 协作编排 | PRD §10 | Pipeline 模式（串联）、Ensemble 模式（并联） |
| `role_matching.py` | 角色匹配 | PRD §10.4 | `role_staffing` 配置解析、auto_spawn、模板匹配 |
| `models.py` | 数据模型 | — | 所有 dataclass 定义 |
| `adapters/protocol.py` | Adapter 协议 | PRD §4.2 | `AgentAdapter` Protocol 定义 |
| `adapters/base.py` | Adapter 基类 | PRD §4.2 | `BaseAdapter` 公共逻辑和默认实现 |
| `adapters/claude_code.py` | Claude 适配器 | PRD §4.2 | `ClaudeCodeAdapter`：Anthropic API 调用、流式输出 |

---

## 2. 数据流

```
用户输入 (Command / @mention)
    │
    ▼
Hook Pipeline
    │
    ├── [pre_send] af.resource_guard ─── 检查配额 ── 拒绝? ── 返回错误
    │
    ├── [after_write] af.on_command ──── /af:* 命令处理
    │                                      ├── spawn → InstanceManager.spawn()
    │                                      ├── destroy → InstanceManager.destroy()
    │                                      ├── list → InstanceManager.list()
    │                                      ├── wake → InstanceManager.wake()
    │                                      ├── sleep → InstanceManager.sleep()
    │                                      ├── config → 修改 Agent 配置
    │                                      ├── templates → TemplateRegistry.list()
    │                                      └── register-template → TemplateRegistry.register()
    │
    ├── [after_write] af.on_mention ──── @agent 消息处理
    │                                      ├── ContextBuilder.build() → Segment
    │                                      ├── ResourceGuard 检查并发
    │                                      └── Adapter.handle_message() → 流式响应
    │
    ├── [after_write] af.auto_wake ──── 自动唤醒 SLEEPING Agent
    │
    └── [periodic] af.idle_check ─────── 定期检查 idle_timeout
                                            └── ACTIVE → SLEEPING
```

### 完整请求处理流程

1. **Command 输入**：用户发送 `/af:spawn --template code-reviewer --name bot`
2. **pre_send 阶段**：`af.resource_guard` 检查全局 Agent 数限制
3. **CRDT 写入**：消息写入 Timeline
4. **after_write 阶段**：`af.on_command` 识别 `ns=af`，分发到 `spawn` 处理器
5. **Agent 创建**：`InstanceManager.spawn()` → 创建 Identity → 加入 Room
6. **返回结果**：写入 `ext.command_result` 消息

---

## 3. Hook Pipeline 对接

AgentForge 注册 5 个 Hook，优先级均在 Socialware 范围（100+）：

| Hook | Phase | Priority | 触发条件 | 实现文件 |
|------|-------|----------|---------|---------|
| `af.on_command` | after_write | 110 | `ext.command.ns == 'af'` | `hooks/on_command.py` |
| `af.on_mention` | after_write | 105 | Timeline 写入 + body 含 `@agent` 引用 | `hooks/on_mention.py` |
| `af.auto_wake` | after_write | 104 | Agent 为 SLEEPING 且收到 @mention | `hooks/auto_wake.py` |
| `af.resource_guard` | pre_send | 101 | `ext.command.ns == 'af'` 相关操作 | `hooks/resource_guard.py` |
| `af.idle_check` | periodic | 100 | 每 5 分钟定时检查 | `hooks/idle_check.py` |

### Hook 执行顺序

对于一条 @mention 消息，Hook 按以下顺序执行：

```
1. af.resource_guard [p101, pre_send]   → 检查并发/预算
2. identity.sign [pre_send, 最高]       → 签名（Engine Built-in）
3. CRDT 写入
4. af.idle_check [p100, periodic]       → 定期扫描（独立周期）
5. af.auto_wake [p104, after_write]     → 如果 Agent SLEEPING，唤醒
6. af.on_mention [p105, after_write]    → 构建 Segment，调用 Adapter
7. af.on_command [p110, after_write]    → 仅命令消息触发
```

---

## 4. Adapter Protocol 模式

Adapter 采用 Protocol（结构化子类型）模式，支持运行时检查：

```python
@runtime_checkable
class AgentAdapter(Protocol):
    async def handle_message(...) -> AsyncIterator[AgentChunk]: ...
    async def handle_tool_result(...) -> AsyncIterator[AgentChunk]: ...
    def capabilities(self) -> AgentCapabilities: ...
```

继承关系：

```
AgentAdapter (Protocol)
    │
    ├── BaseAdapter (抽象基类，提供默认实现)
    │     ├── ClaudeCodeAdapter (Anthropic API)
    │     ├── GeminiAdapter (未来)
    │     └── CustomAdapter (用户自定义)
    │
    └── 任何满足 Protocol 签名的类（duck typing）
```

详见 [adapter-protocol.md](adapter-protocol.md)。

---

## 5. 文件目录结构

```
ezagent/socialware/agent-forge/
├── manifest.toml                    # Socialware 声明
│
├── src/                             # Python 实现
│   ├── __init__.py
│   ├── models.py                    # 数据模型（AgentTemplate, AgentInstance, AgentMessage 等）
│   ├── core.py                      # AgentForge 主类
│   ├── template_registry.py         # 模板注册与发现
│   ├── instance_manager.py          # Agent 实例 CRUD + 状态管理
│   ├── lifecycle.py                 # 生命周期状态机
│   ├── resource_guard.py            # 资源控制
│   ├── context_builder.py           # Conversation Segment 构建
│   ├── cooperation.py               # 协作编排
│   ├── role_matching.py             # Role-based Agent Matching
│   └── adapters/
│       ├── __init__.py
│       ├── protocol.py              # AgentAdapter Protocol 定义
│       ├── base.py                  # BaseAdapter 公共逻辑
│       └── claude_code.py           # ClaudeCodeAdapter
│
├── templates/                       # 预置 Agent 模板
│   ├── code-reviewer.toml
│   ├── task-worker.toml
│   └── security-auditor.toml
│
├── agents/                          # Agent 实例配置（运行时生成）
│
├── hooks/                           # Hook 实现
│   ├── on_command.py
│   ├── on_mention.py
│   ├── auto_wake.py
│   ├── idle_check.py
│   └── resource_guard.py
│
└── tests/                           # 测试
    ├── test_template_registry.py
    ├── test_instance_manager.py
    ├── test_lifecycle.py
    ├── test_context_builder.py
    ├── test_resource_guard.py
    ├── test_cooperation.py
    └── test_adapters.py
```

---

## 6. Agent Lifecycle Flow

```
                 spawn              idle_timeout
    CREATED ──────────> ACTIVE <──────────> SLEEPING
                          │                     |
                          │    @mention         |
                          │    auto_wake        |
                          │                     |
                          v        destroy      |
                       DESTROYED <──────────────┘
```

| 状态转换 | 触发条件 | 动作 |
|---------|---------|------|
| CREATED -> ACTIVE | `/af:spawn` 命令 | 创建 Identity，加入 Room，注册 Hook |
| ACTIVE -> SLEEPING | idle_timeout 超时 | 释放 Adapter 进程/连接 |
| SLEEPING -> ACTIVE | @mention 或 `/af:wake` | 重建 Adapter，恢复 Identity |
| ACTIVE -> DESTROYED | `/af:destroy` 命令 | 注销 Hook，退出 Room，归档 Identity |
| SLEEPING -> DESTROYED | `/af:destroy` 命令 | 归档 Identity |

关键设计原则：**Agent Identity（持久）与 Agent Process（临时）分离**。Identity 存在于 CRDT 协议层，进程是本地运营细节。
