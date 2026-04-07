"""
AgentScope Agent 实现

AgentScope 的核心设计: Agent 接收 Msg，返回 Msg
前端类比: 纯函数组件 (props in, props out)
"""

from typing import Optional, Callable, List
from .message import Msg
from .model_client import DeepSeekModelClient


class AgentBase:
    """
    Agent 基类

    AgentScope 核心设计理念:
        agent(msg) -> msg
    一切 Agent 都是 Msg 的变换函数

    前端类比: React 纯组件
        Component(props) -> JSX
    """

    def __init__(self, name: str, sys_prompt: str = ""):
        self.name = name
        self.sys_prompt = sys_prompt
        self.history: List[Msg] = []

    def __call__(self, msg: Msg) -> Optional[Msg]:
        """让 Agent 可以像函数一样调用: agent(msg)"""
        return self.reply(msg)

    def reply(self, msg: Msg) -> Optional[Msg]:
        """子类实现具体响应逻辑"""
        raise NotImplementedError

    def observe(self, msg: Msg):
        """观察消息，加入历史但不响应"""
        self.history.append(msg)

    def _make_response(self, content: str) -> Msg:
        """构造响应消息"""
        return Msg(name=self.name, content=content, role="assistant")


class AssistantAgent(AgentBase):
    """
    AI 助手 Agent - 调用 LLM 生成响应

    前端类比: 连接 Redux Store 的智能组件
    """

    def __init__(self, name: str, sys_prompt: str, model_client: DeepSeekModelClient):
        super().__init__(name, sys_prompt)
        self.model_client = model_client

    def reply(self, msg: Msg) -> Msg:
        self.history.append(msg)
        content = self.model_client.chat_with_msg(self.sys_prompt, self.history)
        response = self._make_response(content)
        self.history.append(response)
        return response


class UserAgent(AgentBase):
    """
    用户 Agent - 不调用 LLM，仅透传或获取用户输入

    前端类比: 展示组件 (Presentational Component)
    """

    def __init__(self, name: str = "User"):
        super().__init__(name)

    def reply(self, msg: Msg) -> Optional[Msg]:
        """用户 Agent 不自动回复"""
        self.history.append(msg)
        return None

    def input(self, content: str) -> Msg:
        """创建用户输入消息"""
        return Msg(name=self.name, content=content, role="user")


class DialogAgent(AgentBase):
    """
    对话 Agent - 支持自定义回复逻辑的灵活 Agent

    前端类比: 高阶组件 (HOC)
    """

    def __init__(
        self,
        name: str,
        sys_prompt: str,
        model_client: DeepSeekModelClient,
        reply_handler: Optional[Callable[[Msg, List[Msg]], Optional[str]]] = None
    ):
        super().__init__(name, sys_prompt)
        self.model_client = model_client
        self.reply_handler = reply_handler

    def reply(self, msg: Msg) -> Optional[Msg]:
        self.history.append(msg)

        # 先尝试自定义处理器
        if self.reply_handler:
            result = self.reply_handler(msg, self.history)
            if result is not None:
                response = self._make_response(result)
                self.history.append(response)
                return response

        # 默认 LLM 响应
        content = self.model_client.chat_with_msg(self.sys_prompt, self.history)
        response = self._make_response(content)
        self.history.append(response)
        return response
