# 贡献与学习记录规范

**简体中文** | [English](./CONTRIBUTING.en.md)

## 每周工作流

1. 创建 `weeks/weekNN-topic/`，先写中英文目标与验收标准。
2. 实现代码和测试；默认测试不得访问真实外部服务。
3. 在 `docs/notes.md` 与 `docs/notes.en.md` 记录概念、决策和踩坑。
4. 在实验报告中记录环境、输入、方法、原始结果与结论，禁止把模拟结果冒充真实测量。
5. 完成静态检查、类型检查、单元测试和必要的真实集成测试。
6. 学习者完成代码讲解和答辩，再把状态改为“已完成”。
7. 形成一次周完成提交；不要为了好看而伪造过去进度。

## 文档约定

- 中文默认文件：`README.md`、`notes.md`、`report.md`。
- 英文对应文件：`README.en.md`、`notes.en.md`、`report.en.md`。
- 每对文档顶部互相链接，内容与状态应同步更新。
- 命令、配置名和代码标识符保持原文，不做生硬翻译。

## 提交约定

初始化提交：

```text
chore: initialize 16-week AI engineering roadmap
```

周完成提交：

```text
feat(week-01): complete unified model client
feat(week-02): complete model API experiments
```

一个周完成提交应包含该周最终代码、测试、双语文档和实验证据。学习过程中的临时修改可以保留在本地；如果需要远程备份，应使用分支，最终仍以一个可审查的周完成提交合并。

## 安全边界

禁止提交 API Key、`.env`、Cookie、访问令牌、内部 URL、客户数据、敏感 Prompt、模型权重或包含隐私信息的日志。提交前至少执行：

```bash
git diff --cached
git grep -nE '(api[_-]?key|token|secret|password)'
```

第二条命令会产生误报，必须人工审阅；它不能替代专业的密钥扫描。
