"""ep01 · 最小 agent：模型 + 一个 while 循环。

用法：python agent.py "磁盘为什么满了？"

LangChain 在这里只做三件事：包装模型接口、从函数生成工具定义、提供四种消息类型。
循环本身是手写的，这正是本期要讲的东西。
"""

import shlex
import subprocess
import sys

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_deepseek import ChatDeepSeek

MAX_STEPS = 10  # 步数上限：模型一直要工具时的兜底
READ_ONLY = ["cat", "df", "du", "grep", "head", "ls", "ps", "stat", "tail", "uptime", "wc"]

SYSTEM = """你是一个排查线上故障的运维助手，就运行在出故障的这台机器上。
用 run_command 工具查看现场，每次只执行一条命令，根据输出决定下一步查什么。
只查和问题直接有关的东西，一旦能确定根因就停下，不要为了再确认一遍而多查。
然后直接给出结论：根因是什么、依据是哪条输出、建议怎么处理。"""


@tool(description=f"在本机执行一条只读命令并返回输出。只能用 {'、'.join(READ_ONLY)}；"
                  "没有 shell，所以不支持管道、重定向和通配符。")
def run_command(command: str) -> str:
    args = shlex.split(command)
    if not args or args[0] not in READ_ONLY:
        return f"拒绝执行：只允许 {'、'.join(READ_ONLY)}"
    # 输出先过一道 head -c，最多收 10MB，免得一条命令把内存撑爆（怎么省上下文留到第 4 期）
    with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT) as child:
        try:
            done = subprocess.run(["head", "-c", "10000000"], stdin=child.stdout, capture_output=True,
                                  text=True, errors="replace", timeout=30)
        finally:
            child.kill()
    return done.stdout.strip() or "（没有输出）"


TOOLS = {run_command.name: run_command}


def run(question: str, model) -> str:
    # agent 的全部状态就是这个消息列表：system、user 开头，
    # 之后每轮追加一条 assistant，再为它请求的每个工具调用追加一条 tool
    messages = [SystemMessage(SYSTEM), HumanMessage(question)]

    step = 0
    while step < MAX_STEPS:
        step += 1
        reply = model.invoke(messages)  # 模型只决定下一步做什么
        messages.append(reply)

        if not (reply.tool_calls or reply.invalid_tool_calls):
            return reply.content  # 停止条件一：模型不再请求工具，这条回复就是结论

        for call in reply.tool_calls:  # 执行由 harness 来做，结果作为 tool 消息追加回去
            print(f"[第 {step} 步] {call['name']}: {call['args']}")
            try:
                result = TOOLS[call["name"]].invoke(call["args"])
            except Exception as e:  # 工具名不存在、参数不对、命令超时：把错误告诉模型，让它自己改
                result = f"工具调用失败：{type(e).__name__}: {e}"
            lines = [line[:120] for line in result.splitlines()]  # 只是缩短打印，模型拿到的是完整结果
            print("    " + "\n    ".join(lines[:10]) + (f"\n    …（共 {len(lines)} 行）" if len(lines) > 10 else ""))
            messages.append(ToolMessage(result, tool_call_id=call["id"]))

        for call in reply.invalid_tool_calls:  # 参数不是合法 JSON 的调用也要回一条 tool 消息
            messages.append(ToolMessage(f"参数不是合法 JSON：{call['error']}", tool_call_id=call["id"]))

    return f"已经到了 {MAX_STEPS} 步上限，还没有得出结论。"  # 停止条件二：步数用完


def main() -> None:
    question = " ".join(sys.argv[1:]) or "磁盘为什么满了？"
    model = ChatDeepSeek(
        model="deepseek-flash",
        # DeepSeek 默认开启思考模式，官方文档要求带工具时把每轮的 reasoning_content 原样传回，
        # 否则报 400；而 langchain-deepseek 1.2.1 不会回传。2026-11 实测不回传也没报错，
        # 但这个行为没有保证，所以这里关掉。
        extra_body={"thinking": {"type": "disabled"}},
    ).bind_tools(list(TOOLS.values()))
    print(run(question, model))


if __name__ == "__main__":
    main()
