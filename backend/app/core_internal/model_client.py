"""
DeepSeek 模型客户端
"""

import os
from typing import List
from openai import OpenAI
from dotenv import load_dotenv
from .message import Msg

load_dotenv()


class DeepSeekModelClient:
    """
    DeepSeek 模型客户端
    前端类比: Axios 实例
    """

    def __init__(self, api_key: str = None, base_url: str = None, model: str = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com/v1")
        self.model = model or os.getenv("OPENAI_MODEL", "deepseek-chat")

        if not self.api_key:
            raise ValueError("API Key 未配置，请在 .env 文件中设置 OPENAI_API_KEY")

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def chat(self, messages: List[dict], temperature: float = 0.7) -> str:
        """调用 LLM 接口"""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature
        )
        return response.choices[0].message.content

    def chat_with_msg(self, system: str, history: List[Msg], temperature: float = 0.7) -> str:
        """基于 Msg 列表调用 LLM"""
        messages = [{"role": "system", "content": system}]
        messages += [m.to_dict() for m in history]
        return self.chat(messages, temperature)


class StubDeepSeekModelClient:
    """无 OPENAI_API_KEY 时使用，供本地与自动化测试跑通连接与对局循环。"""

    def chat(self, messages: List[dict], temperature: float = 0.7) -> str:
        blob = " ".join(str(m.get("content", "")) for m in messages)
        if "JSON" in blob or "除掉" in blob:
            return '{"target": "张飞", "reason": "stub"}'
        return "（演习模式）暂观局势。"

    def chat_with_msg(self, system: str, history: List[Msg], temperature: float = 0.7) -> str:
        messages = [{"role": "system", "content": system}]
        messages += [m.to_dict() for m in history]
        return self.chat(messages, temperature)


def create_game_model_client():
    key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not key:
        return StubDeepSeekModelClient()
    return DeepSeekModelClient()


def is_stub_model_client(client: object) -> bool:
    """A-4：是否演习 Stub（无真实 API Key）。"""
    return isinstance(client, StubDeepSeekModelClient)
