# Adapter Protocol 开发指南

---

## 1. 概述

AgentForge 通过 **Adapter Protocol** 将外部 AI 能力桥接到 ezagent 协议中。所有 Agent 适配器实现统一的 Protocol 接口，确保不同 AI 后端（Claude、Gemini、自定义 LLM 等）可以无缝集成。

**代码位置**：`ezagent/socialware/agent-forge/src/adapters/`

---

## 2. AgentAdapter Protocol

AgentAdapter 使用 Python `typing.Protocol`（结构化子类型），支持 `runtime_checkable`：

```python
from typing import Any, AsyncIterator, Protocol, runtime_checkable

@runtime_checkable
class AgentAdapter(Protocol):
    async def handle_message(
        self, message: AgentMessage, context: AgentContext
    ) -> AsyncIterator[AgentChunk]:
        """处理一条消息，流式返回结果。"""
        ...

    async def handle_tool_result(
        self, tool_use_id: str, result: Any
    ) -> AsyncIterator[AgentChunk]:
        """处理工具调用结果（仅 API-based Adapter 使用）。"""
        ...

    def capabilities(self) -> AgentCapabilities:
        """声明 Adapter 支持的能力。"""
        ...
```

### 方法说明

| 方法 | 说明 | 调用时机 |
|------|------|---------|
| `handle_message` | 接收用户消息和上下文，流式返回 Agent 响应 | 每次 @mention 或命令触发时 |
| `handle_tool_result` | 接收工具调用的执行结果，继续生成响应 | Agent 发起 tool_use 后 |
| `capabilities` | 声明 Adapter 支持的能力集 | Agent spawn 时检查 |

---

## 3. 数据类型参考

所有数据类型定义在 `src/models.py` 中。

### AgentMessage

Agent 接收到的触发消息：

```python
@dataclass
class AgentMessage:
    content: str                          # 用户消息内容
    author: str                           # 发送者 Entity ID
    room_id: str                          # Room ID
    ref_id: str                           # 触发消息的 Ref ID
    command: Optional[dict[str, Any]] = None  # 如果是命令触发，包含命令信息
```

### AgentContext

Agent 处理消息时的上下文环境：

```python
@dataclass
class AgentContext:
    segment: list[ContextMessage] = field(default_factory=list)
        # Conversation Segment（从 Room 历史中提取的相关上下文）
    room_members: list[dict[str, Any]] = field(default_factory=list)
        # Room 成员列表（含 Role 信息）
    working_dir: Optional[str] = None
        # Agent 工作目录（沙箱路径）
    system_prompt: str = ""
        # soul.md 的内容
    max_tokens: int = 4096
        # 最大输出 token 数
```

### ContextMessage

Conversation Segment 中的单条上下文消息：

```python
@dataclass
class ContextMessage:
    content: str      # 消息内容
    author: str       # 发送者
    ref_id: str       # 消息 Ref ID
    timestamp: str    # 时间戳
```

### AgentChunk

Agent 流式输出的单个数据块：

```python
@dataclass
class AgentChunk:
    type: str          # "text" | "tool_use" | "tool_result" | "done" | "error"
    content: Any = None
```

| type 值 | content 类型 | 说明 |
|---------|-------------|------|
| `"text"` | `str` | 文本内容片段 |
| `"tool_use"` | `dict` | 工具调用请求（含 tool_name, input） |
| `"tool_result"` | `Any` | 工具调用结果 |
| `"done"` | `None` | 流式输出完成 |
| `"error"` | `str` | 错误信息 |

### AgentCapabilities

Adapter 能力声明：

```python
@dataclass
class AgentCapabilities:
    streaming: bool = True          # 是否支持流式输出
    tool_use: bool = False          # 是否支持工具调用
    max_context_tokens: int = 8000  # 最大上下文 token 数
```

---

## 4. BaseAdapter

`BaseAdapter` 提供 `AgentAdapter` Protocol 的默认实现，自定义 Adapter 通常继承此类：

```python
class BaseAdapter:
    def __init__(self, config: dict[str, Any]):
        self.config = config

    async def handle_message(
        self, message: AgentMessage, context: AgentContext
    ) -> AsyncIterator[AgentChunk]:
        async for chunk in self._generate(message, context):
            yield chunk

    async def _generate(
        self, message: AgentMessage, context: AgentContext
    ) -> AsyncIterator[AgentChunk]:
        raise NotImplementedError

    async def handle_tool_result(
        self, tool_use_id: str, result: Any
    ) -> AsyncIterator[AgentChunk]:
        yield AgentChunk(type="error", content="Tool use not supported by this adapter")

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities()
```

### 关键设计

- `handle_message` 委托给 `_generate`，子类只需重写 `_generate`
- `handle_tool_result` 默认返回 "不支持" 错误，支持 tool_use 的 Adapter 应覆写
- `capabilities` 默认返回基础能力（streaming=True, tool_use=False）

---

## 5. ClaudeCodeAdapter 示例

`ClaudeCodeAdapter` 是内置的 Anthropic Claude API 适配器，展示了完整的 Adapter 实现模式：

```python
class ClaudeCodeAdapter(BaseAdapter):
    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.model = config.get("model", "sonnet")
        self.api_key = config.get("api_key", "")

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities(streaming=True, tool_use=True, max_context_tokens=8000)

    async def _generate(
        self, message: AgentMessage, context: AgentContext
    ) -> AsyncIterator[AgentChunk]:
        messages = self._build_messages(message, context)
        async for event in self._stream_api(messages, context.system_prompt):
            event_type = event.get("type", "")
            if event_type == "content_block_delta":
                delta = event.get("delta", {})
                if "text" in delta:
                    yield AgentChunk(type="text", content=delta["text"])
                elif "tool_use" in delta:
                    yield AgentChunk(type="tool_use", content=delta["tool_use"])
            elif event_type == "message_stop":
                yield AgentChunk(type="done", content=None)
            elif event_type == "error":
                yield AgentChunk(type="error", content=event.get("error", "Unknown error"))
```

### 实现要点

1. **继承 BaseAdapter**：只需重写 `_generate` 和 `capabilities`
2. **消息构建**：`_build_messages` 将 `AgentContext.segment` 转换为 API 消息格式
3. **流式处理**：`_stream_api` 封装 Anthropic API 的 SSE 流
4. **Chunk 类型映射**：将 API 事件类型映射到 `AgentChunk.type`

---

## 6. 创建自定义 Adapter

### 方式一：继承 BaseAdapter（推荐）

```python
from agent_forge.src.adapters.base import BaseAdapter
from agent_forge.src.models import (
    AgentMessage, AgentContext, AgentChunk, AgentCapabilities,
)

class MyCustomAdapter(BaseAdapter):
    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.endpoint = config.get("endpoint", "http://localhost:8080")

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities(
            streaming=True,
            tool_use=False,
            max_context_tokens=4096,
        )

    async def _generate(
        self, message: AgentMessage, context: AgentContext
    ) -> AsyncIterator[AgentChunk]:
        # 1. 构建请求
        prompt = self._build_prompt(message, context)

        # 2. 调用后端 API（流式）
        async for token in self._call_api(prompt):
            yield AgentChunk(type="text", content=token)

        # 3. 完成
        yield AgentChunk(type="done", content=None)
```

### 方式二：直接实现 Protocol（duck typing）

任何满足 `AgentAdapter` 三个方法签名的类都可以作为 Adapter，无需显式继承：

```python
class MinimalAdapter:
    async def handle_message(self, message, context):
        yield AgentChunk(type="text", content="Hello from minimal adapter!")
        yield AgentChunk(type="done", content=None)

    async def handle_tool_result(self, tool_use_id, result):
        yield AgentChunk(type="error", content="Not supported")

    def capabilities(self):
        return AgentCapabilities(streaming=True, tool_use=False)

# 运行时验证
assert isinstance(MinimalAdapter(), AgentAdapter)  # True
```

---

## 7. 流式输出模式

所有 Adapter 都采用 `AsyncIterator[AgentChunk]` 的流式输出模式：

```
handle_message() 调用
    │
    ├── yield AgentChunk(type="text", content="正在")
    ├── yield AgentChunk(type="text", content="分析")
    ├── yield AgentChunk(type="text", content="代码...")
    ├── yield AgentChunk(type="tool_use", content={...})  # 可选：工具调用
    │     │
    │     └── handle_tool_result() 调用
    │           ├── yield AgentChunk(type="text", content="工具结果...")
    │           └── yield AgentChunk(type="done", content=None)
    │
    └── yield AgentChunk(type="done", content=None)       # 必须：结束标记
```

### 规则

1. **必须以 `done` 结束**：每次调用最终必须 yield 一个 `type="done"` 的 Chunk
2. **错误不中断流**：遇到错误时 yield `type="error"` 的 Chunk，然后 yield `done`
3. **text 粒度自由**：text chunk 可以是单个 token 也可以是整段文字
4. **tool_use 阻塞**：yield `tool_use` 后，AgentForge 会执行工具并调用 `handle_tool_result`
