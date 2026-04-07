"""
AgentScope 消息结构

AgentScope 中一切通信都基于 Msg 对象传递
前端类比：Redux Action
"""

from dataclasses import dataclass, field
from typing import Any, Optional
import time
import uuid


@dataclass
class Msg:
    """
    消息对象 - AgentScope 的核心数据结构

    前端类比:
        Redux Action = { type: 'SEND_MSG', payload: { name, content, role } }
    """
    name: str                        # 发送者名称
    content: Any                     # 消息内容
    role: str = "user"               # 角色: system / user / assistant
    url: Optional[str] = None        # 可选附件 URL
    timestamp: str = field(default_factory=lambda: str(time.time()))
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])

    def to_dict(self) -> dict:
        """转为 LLM messages 格式"""
        return {
            "role": self.role,
            "content": f"[{self.name}]: {self.content}"
        }

    def __str__(self) -> str:
        return f"Msg(name={self.name}, role={self.role}, content={self.content})"
