"""
AgentScope Pipeline 流水线

Pipeline 是 AgentScope 的核心调度机制
将多个 Agent 串联成工作流

前端类比: Redux middleware chain / Promise.all / pipe()
"""

from typing import List, Optional, Callable
from .message import Msg
from .agents import AgentBase


class SequentialPipeline:
    """
    顺序流水线 - 消息依次经过每个 Agent

    前端类比:
        const pipeline = pipe(agent1, agent2, agent3)
        pipeline(initialMsg)

    数据流:
        msg -> agent1 -> msg1 -> agent2 -> msg2 -> agent3 -> msg3
    """

    def __init__(self, agents: List[AgentBase], terminate_key: str = "TERMINATE"):
        self.agents = agents
        self.terminate_key = terminate_key

    def run(self, initial_msg: Msg, verbose: bool = True) -> Msg:
        """
        运行流水线

        Args:
            initial_msg: 初始消息
            verbose: 是否打印过程

        Returns:
            最后一条有效消息
        """
        current_msg = initial_msg

        if verbose:
            print(f"\n[Task] {initial_msg.name}: {initial_msg.content}\n")

        for agent in self.agents:
            if current_msg is None:
                break

            response = agent(current_msg)

            if response is None:
                continue

            if verbose:
                print(f"[{response.name}]: {response.content}\n")

            current_msg = response

            if self.terminate_key and self.terminate_key in str(response.content):
                if verbose:
                    print(f"--- 流水线终止 ({self.terminate_key}) ---\n")
                break

        return current_msg


class RoundRobinPipeline:
    """
    轮询流水线 - 多个 Agent 轮流响应，适合多轮对话

    前端类比: 游戏中的回合制，轮到谁谁行动
    """

    def __init__(
        self,
        agents: List[AgentBase],
        max_rounds: int = 5,
        terminate_key: str = "TERMINATE"
    ):
        self.agents = agents
        self.max_rounds = max_rounds
        self.terminate_key = terminate_key

    def run(self, initial_msg: Msg, verbose: bool = True) -> Msg:
        current_msg = initial_msg

        if verbose:
            print(f"\n[Task] {initial_msg.name}: {initial_msg.content}\n")

        for round_idx in range(self.max_rounds):
            for agent in self.agents:
                if current_msg is None:
                    continue

                response = agent(current_msg)

                if response is None:
                    continue

                if verbose:
                    print(f"[{response.name}]: {response.content}\n")

                current_msg = response

                if self.terminate_key and self.terminate_key in str(response.content):
                    if verbose:
                        print(f"--- 对话终止 ---\n")
                    return current_msg

        return current_msg


def run_pipeline(
    agents: List[AgentBase],
    initial_msg: Msg,
    verbose: bool = True
) -> Msg:
    """
    函数式流水线入口

    前端类比:
        const result = await pipe(fn1, fn2, fn3)(initialValue)
    """
    pipeline = SequentialPipeline(agents)
    return pipeline.run(initial_msg, verbose)
