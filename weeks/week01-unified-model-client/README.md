# AI 工程化学习路线 — 第 1 周

**简体中文** | [English](./README.en.md)

本周实现一个与厂商无关的异步流式聊天客户端。OpenAI SDK 和 Ollama 的响应类型只存在于适配器中，业务代码只依赖 `ChatRequest`、`ChatChunk`、`ProviderHealth` 和统一异常。

## 1. 初始化

项目要求 Python 3.12，使用 `uv` 管理依赖和虚拟环境。

```bash
cd weeks/week01-unified-model-client
uv sync
cp .env.example .env
```

只在本地 `.env` 中设置 `DASHSCOPE_API_KEY`。不得把密钥粘贴到聊天、源码、Shell 历史、报告或 Git 中。`.env` 已被忽略，`.env.example` 只有变量名和非敏感默认值。

千问地址和模型名均来自配置。若百炼控制台为工作空间提供了专属地址，使用 `QWEN_BASE_URL` 覆盖默认兼容地址。安装本地模型：

```bash
ollama pull qwen3:14b
```

## 2. 运行

```bash
uv run ai-lab chat --provider fake --prompt "hello"
uv run ai-lab chat --provider qwen-cloud --prompt "用一句话解释幂等性"
uv run ai-lab chat --provider qwen-local --prompt "用一句话解释幂等性"
uv run ai-lab compare --prompt "用一句话解释幂等性"
uv run ai-lab health
```

云端健康检查会执行一次极短生成，以验证密钥、地址和模型，而不只是检查 DNS，因此可能产生极少量费用，不应作为高频生产存活探针。

`compare` 顺序执行 Provider，避免两个模型争抢本地算力。它输出 Provider/模型、首 Token 时间（TTFT）、总耗时、字符数、Token 数和标准化结果。Provider 未返回 Token 数时明确显示 `unknown`，不猜测。

## 3. 验证

默认测试不会访问真实 Provider。OpenAI 兼容接口和 Ollama HTTP 由 `respx` 拦截，确定性行为与故障注入使用 `FakeProvider`。

```bash
uv run ruff check .
uv run mypy src
uv run pytest
```

真实集成测试必须显式开启：

```bash
RUN_LIVE_TESTS=1 uv run pytest -m integration
```

云端测试还需要 `DASHSCOPE_API_KEY`；本地测试要求 Ollama 正在运行且 `OLLAMA_MODEL` 已安装。

## 4. 设计边界

- `models.py`：不可变、与厂商无关的 DTO。
- `providers/base.py`：稳定的业务端口。
- `qwen_cloud.py`、`ollama.py`：厂商适配器。
- `fake.py`：确定性故障注入，不是“玩具实现”。
- `metrics.py`：只消费 `ChatProvider`，没有厂商分支。
- `cli.py`：只在组合根中把配置名映射为 Provider。

千问只重试“第一个 Chunk 发出前”的可重试错误。部分内容已经交给调用者后再自动重试会复制前缀并破坏逻辑响应。取消请求不会被包装为 Provider 错误，而是继续向上传播，同时流式上下文负责关闭连接。

## 5. 本周完成标准

在把本周标为完成之前，学习者需要亲自实现一个小改动（例如 `FakeScenario.EMPTY_STREAM`）并补充测试；随后在不查看答案的情况下解释[知识笔记](./docs/notes.md)中的六个答辩问题。代码、检查、真实实验记录和答辩必须同时通过。

对比实验见[云端/本地对比报告](./docs/comparison-report.md)。
