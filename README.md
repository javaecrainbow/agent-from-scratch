# agent-from-scratch

「手搓 Agent」系列图文的配套代码，文章发布在微信公众号「影浪涯聊 IT」。这个系列从 100 行代码开始，一步步手写出一个能排查线上故障的 AIOps agent。

代码用 Python 写，模型用 DeepSeek。LangChain 只用来包装模型接口、生成工具定义和提供消息类型，agent 的循环是手写的。

## 运行

需要 macOS 或 Linux（Windows 请用 WSL）、Python 3.11 及以上（用 `python3 --version` 确认，macOS 自带的 3.9 装不上依赖），和一个 [DeepSeek API key](https://platform.deepseek.com/api_keys)。

```bash
git clone https://github.com/javaecrainbow/agent-from-scratch.git
cd agent-from-scratch
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DEEPSEEK_API_KEY=sk-...
```

先造一个现场：往 `/tmp/ep01` 里写一个 300MB 的日志，再让 agent 去查。

```bash
mkdir -p /tmp/ep01/logs
yes "2026-11-29 18:00:01 ERROR payment-gateway timeout, retrying" | head -c 300000000 > /tmp/ep01/logs/app.log
python agent.py "/tmp/ep01 占了很多磁盘，帮我查查原因"
```

看完用 `rm -r /tmp/ep01` 删掉。也可以直接问你自己机器上的问题，比如 `python agent.py "磁盘为什么满了？"`；不过每条命令 30 秒超时，在大磁盘上对整个目录树跑 `du` 多半查不完。

agent 会在你的机器上执行命令。目前它只能跑 `agent.py` 里 `READ_ONLY` 列出的几个只读命令，不会写入或删除文件。但读什么由模型决定：你的账号能读到的文件、进程列表，以及 `ps` 可能带出的环境变量，都会随命令输出原样发给 DeepSeek 的接口。这一期还没有沙箱（第 3 期才加），介意的话请在虚拟机或容器里运行。

## 怎么对照着读

全系列共用这一份代码，每期文章发布时打一个 tag。想看某一期结束时的代码，切到对应 tag 即可：

```bash
git checkout ep01
```

| tag | 主题 | 这一期结束时 agent 多了什么 |
|---|---|---|
| ep01 | 100 行代码的最小 agent | 能循环调用一个工具并自己停下 |
| ep02 | 工具设计 | 查日志、查指标、查变更三个专用工具 |
| ep03 | 权限与沙箱 | 操作分级、人工审批、沙箱执行 |
| ep04 | 上下文管理 | 结果截断、历史压缩、窗口预算 |
| ep05 | 记忆与知识 | runbook 检索、技能文件、跨会话记忆 |
| ep06 | 规划与长任务 | 任务清单、循环检测、中断恢复 |
| ep07 | 扩展：子 agent 与 MCP | 并行排查、标准化接入外部系统 |
| ep08 | 可观测与评测 | 轨迹日志、回放、评测集 |
| ep09 | 端到端实战与复盘 | 完整的故障排查闭环 |

## 当前状态

目前写到第 1 期。还没发布的期数没有对应的 tag。

## 反馈

代码或文章里有问题，欢迎提 issue。每个 tag 对应那一期文章发布时的代码，打上之后不再改动，修正会进到后面的提交里。

## 许可

[MIT](LICENSE)
