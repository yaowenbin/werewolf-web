"""
开局前名册校验（A-7）：人数、唯一名、真人席与名册一致。
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .utils import normalize_character_row


def validate_roster_for_start(
    raw_rows: List[Dict],
    human_player_name: Optional[str],
    role_pool: List[str],
) -> Tuple[bool, str]:
    """
    返回 (是否通过, 失败时用户可读中文原因；通过时为空串)。
    """
    rows = [normalize_character_row(r) for r in raw_rows]
    need = len(role_pool)
    if len(rows) != need:
        return (
            False,
            f"开局失败：名册人数为 {len(rows)}，本局板子需要 {need} 人。请调整名册或抽卡至 {need} 人后再开局。",
        )

    names: List[str] = []
    for r in rows:
        nm = (r.get("name") or "").strip()
        if not nm:
            return False, "开局失败：名册中存在空名号，请编辑或删除该条后再开局。"
        names.append(nm)

    if len(set(names)) != len(names):
        return False, "开局失败：名册中存在重复姓名，请确保每人名号唯一。"

    hn = (human_player_name or "").strip()
    if hn and hn not in names:
        return (
            False,
            f"开局失败：真人席「{hn}」不在当前名册中。请从名册选择一名、或留空以全 NPC 推演。",
        )

    return True, ""
