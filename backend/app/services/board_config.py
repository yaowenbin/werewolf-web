"""
板子与身份池（B-0）：单机版默认仅开放 standard_8，与《功能任务书》附录一一致。
"""

from __future__ import annotations

from typing import Dict, List

# 8 人：2 狼 / 预女猎 / 3 民 — 与 roles.ROLES 历史定义一致
_DEFAULT_STANDARD_8: List[str] = [
    "狼人",
    "狼人",
    "预言家",
    "女巫",
    "猎人",
    "村民",
    "村民",
    "村民",
]

# 可扩展多板子：键 -> 身份列表（长度即所需人数）
BOARD_ROLE_POOLS: Dict[str, List[str]] = {
    "standard_8": _DEFAULT_STANDARD_8[:],
}

DEFAULT_BOARD_KEY = "standard_8"


def get_role_pool(board_key: str = DEFAULT_BOARD_KEY) -> List[str]:
    """返回身份池副本，供 assign_roles 使用。"""
    pool = BOARD_ROLE_POOLS.get(board_key)
    if pool is None:
        raise KeyError(f"未知板子: {board_key}")
    return list(pool)


def board_player_count(board_key: str = DEFAULT_BOARD_KEY) -> int:
    return len(get_role_pool(board_key))
