<div align="center">

# AI 工程化学习路线

**面向资深后端工程师的 16 周生产级 AI 工程实践**

**简体中文** | [English](./README.en.md)

</div>

## 项目定位

这不是一套从编程基础讲起的课程，也不以训练大模型或复现论文为主。它面向熟悉 Java、SQL、高并发与大型业务系统，但刚进入 AI 工程领域的开发者，目标是把已有的工程能力迁移到模型调用、检索增强生成（RAG）、智能体、评估、可观测性和部署运维。

学习过程公开记录在这个仓库中：每周一个独立目录，每周结束时形成可运行代码、测试、实验报告和复盘文档。AI 可以协助搭建、审查和故障注入，但学习者必须能解释实现和取舍，才算完成。

## 当前进度

| 周次 | 主题 | 状态 | 交付物 |
|---|---|---|---|
| 01 | 统一模型客户端 | 进行中 | [进入 Week 01](./weeks/week01-unified-model-client/README.md) |
| 02–16 | 见完整路线 | 未开始 | [查看 16 周路线](./ROADMAP.md) |

> “代码已生成”不等于“本周已完成”。完成状态要求代码检查、自动化测试、实验记录和口头答辩全部通过。

## 仓库结构

```text
ai-engineering-roadmap/
├── README.md / README.en.md
├── ROADMAP.md / ROADMAP.en.md
├── CONTRIBUTING.md / CONTRIBUTING.en.md
└── weeks/
    └── week01-unified-model-client/
        ├── README.md / README.en.md
        ├── src/
        ├── tests/
        └── docs/
```

只在某周真正开始时创建对应目录，避免用 15 个空目录制造虚假进度。

## 学习与提交规则

1. 每周先明确目标、验收标准和时间预算。
2. 代码必须能独立运行，默认测试不得依赖真实密钥或外网。
3. 每一份面向读者的 Markdown 文档同时提供简体中文和 English 版本。
4. 每周完成后提交一次，建议格式：`feat(week-02): complete embeddings and semantic retrieval`。
5. 每周提交前执行该目录内规定的静态检查、类型检查和测试。
6. `.env`、API Key、模型权重、敏感 Prompt 和内部业务数据不得进入 Git。

详细流程见[贡献与学习记录规范](./CONTRIBUTING.md)。

## 从 Week 01 开始

```bash
cd weeks/week01-unified-model-client
uv sync
uv run ruff check .
uv run mypy src
uv run pytest
```

具体环境配置、云端千问与本地 Ollama 的运行方式见 [Week 01 指引](./weeks/week01-unified-model-client/README.md)。

## 技术选择原则

- 先理解模型 API、流式协议、超时、重试和错误边界，再使用 LangChain、LangGraph 或 Spring AI。
- PostgreSQL + pgvector 是混合检索学习基线，不被预设为所有场景的“最优向量数据库”；后续会用真实数据与 Qdrant 等专用方案比较召回、延迟、过滤、运维和成本。
- 框架不是成果，能够测量质量、定位故障并解释生产取舍才是成果。

## License

[MIT](./LICENSE) — 可学习、复用和分享；引用时保留版权与许可声明。
