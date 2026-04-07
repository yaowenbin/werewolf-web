"""
随机入幕池：群英来自不同身份标签（文臣 / 武将 / 谋士等），供「抽卡入册」使用。
配图 URL 预留给未来文生图管线挂接。
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Optional

TAG_PRESETS = ["君主", "武将", "谋士", "文臣", "游侠", "方士", "奇才"]

# 每条: name, personality, tags（主标签在前，便于 UI 配色）
RANDOM_ROSTER_POOL: List[Dict[str, Any]] = [
    {"name": "荀彧", "personality": "王佐之才，讲求法度与人心，言辞克制而深远。", "tags": ["文臣", "谋士"]},
    {"name": "郭嘉", "personality": "奇策频出，言语洒脱不羁，善断人性与战机。", "tags": ["谋士", "奇才"]},
    {"name": "贾诩", "personality": "深藏不露，句句留余地，最擅在乱局中自保与制胜。", "tags": ["谋士", "奇才"]},
    {"name": "张辽", "personality": "勇冠三军，令行禁止，说话干脆如刀出鞘。", "tags": ["武将"]},
    {"name": "赵云", "personality": "一身是胆，稳重谦和，危难时话音不高却令人心安。", "tags": ["武将", "游侠"]},
    {"name": "马超", "personality": "西凉骁将，血气方刚，言语如火。", "tags": ["武将"]},
    {"name": "黄忠", "personality": "老将弥坚，寡言重诺，偶露幽默。", "tags": ["武将"]},
    {"name": "魏延", "personality": "锋芒外露，争功心切，语气常带棱角。", "tags": ["武将", "奇才"]},
    {"name": "徐庶", "personality": "孝子志士，临阵多谋，说话温厚。", "tags": ["谋士", "文臣"]},
    {"name": "祢衡", "personality": "恃才傲物，口无遮拦，擅以讥讽挑破虚伪。", "tags": ["文臣", "奇才"]},
    {"name": "左慈", "personality": "方外之士，言辞缥缈难测，似真似假。", "tags": ["方士", "奇才"]},
    {"name": "貂蝉", "personality": "柔中带刚，善于以身世与情义搅动局势。", "tags": ["奇才", "游侠"]},
    {"name": "甄氏", "personality": "温婉知书，含蓄中藏机锋。", "tags": ["文臣", "奇才"]},
    {"name": "司马昭", "personality": "野心渐露，话里常带试探与敲打。", "tags": ["君主", "谋士"]},
    {"name": "钟会", "personality": "自负才略，喜论纵横，暗藏功名之渴。", "tags": ["谋士", "文臣"]},
    {"name": "邓艾", "personality": "务实寡言，奇袭思维，说话直击要害。", "tags": ["武将", "谋士"]},
    {"name": "姜维", "personality": "继承遗志，执着北伐，语气坚决。", "tags": ["武将", "谋士"]},
    {"name": "陆逊", "personality": "少年老成，帷幄周密，言不轻发。", "tags": ["谋士", "文臣"]},
    {"name": "甘宁", "personality": "锦帆豪客，爽烈好动，常以豪言壮语立威。", "tags": ["武将", "游侠"]},
    {"name": "鲁肃", "personality": "敦厚长远，以联盟与大义压小利之争。", "tags": ["文臣", "谋士"]},
]


def draw_entries(count: int = 1, tags_filter: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """从池中抽取若干条（可过滤：至少命中其一标签）。不检查是否与名册重名，由 API 层过滤。"""
    count = max(1, min(5, int(count)))
    pool = list(RANDOM_ROSTER_POOL)
    if tags_filter:
        tags_filter = {t for t in tags_filter if t}
        pool = [p for p in pool if tags_filter & set(p.get("tags") or [])]
        if not pool:
            pool = list(RANDOM_ROSTER_POOL)
    random.shuffle(pool)
    picked: List[Dict[str, Any]] = []
    seen_names: set[str] = set()
    for row in pool:
        if row["name"] in seen_names:
            continue
        seen_names.add(row["name"])
        picked.append(
            {
                "name": row["name"],
                "personality": row["personality"],
                "tags": list(row.get("tags") or ["群雄"]),
                "portrait_url": row.get("portrait_url"),
            }
        )
        if len(picked) >= count:
            break
    return picked
