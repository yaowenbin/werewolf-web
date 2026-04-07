from collections import Counter
from typing import List, Dict, Optional, Tuple


def normalize_character_row(raw: Dict) -> Dict:
    """统一群英字段：性格、身份标签（文臣/武将/谋士等）、可选配图 URL。"""
    name = raw.get("name") or ""
    personality = raw.get("personality")
    if personality is None:
        personality = raw.get("团队") or ""
    tags = raw.get("tags")
    if not tags:
        legacy = raw.get("archetype") or raw.get("职业")
        tags = [legacy] if legacy else ["群雄"]
    if isinstance(tags, str):
        tags = [tags]
    portrait = raw.get("portrait_url") or raw.get("portrait")
    portrait_str: Optional[str] = str(portrait) if portrait not in (None, "") else None
    return {
        "name": name,
        "personality": personality,
        "tags": list(tags),
        "portrait_url": portrait_str,
    }


def check_winning(players: List[Dict]) -> Optional[str]:
    """
    检查胜利条件：
    1. 狼人全灭 -> 好人胜利
    2. 好人 (神职 + 村民) 数量小于或等于狼人 -> 狼人胜利
    """
    alive_players = [p for p in players if p["alive"]]
    werewolves = [p for p in alive_players if p["role"] == "狼人"]
    good_guys = [p for p in alive_players if p["role"] != "狼人"]

    if not werewolves:
        return "好人"
    if len(good_guys) <= len(werewolves):
        return "狼人"
    return None

def majority_vote(votes: List[str]) -> str:
    """统计最高票数得票人"""
    if not votes:
        return ""
    counts = Counter(votes)
    most_common = counts.most_common(1)
    return most_common[0][0]


def tally_votes(votes: List[str]) -> Tuple[Optional[str], bool]:
    """
    统计放逐票：若最高票并列则 (None, True)；否则 (得票最高者, False)。
    """
    if not votes:
        return None, False
    counts = Counter(votes)
    best = max(counts.values())
    leaders = [n for n, ct in counts.items() if ct == best]
    if len(leaders) > 1:
        return None, True
    return leaders[0], False


def normalize_vote_target(
    text: str, alive_names: List[str], voter_name: str
) -> Optional[str]:
    """校验投票目标：须为存活者且非本人；弃权返回 None。"""
    if not text or not str(text).strip():
        return None
    t = str(text).strip()
    low = t.lower()
    if low in ("弃", "弃权", "放弃", "pass", "abstain", "none", "-"):
        return None
    if t not in alive_names:
        return None
    if t == voter_name:
        return None
    return t

def get_alive_player_names(players: List[Dict]) -> List[str]:
    """获取当前存活的玩家姓名"""
    return [p["name"] for p in players if p["alive"]]

def find_player_by_name(players: List[Dict], name: str) -> Optional[Dict]:
    """通过姓名查找玩家"""
    for p in players:
        if p["name"] == name:
            return p
    return None


def wolf_consensus_target(raw_targets: List[Optional[str]]) -> Optional[str]:
    """
    附录六 6.1：两名狼人须刀同一目标，否则空刀。
    `raw_targets` 顺序与存活狼一一对应。
    """
    if len(raw_targets) == 1:
        return raw_targets[0]
    if len(raw_targets) >= 2:
        a, b = raw_targets[0], raw_targets[1]
        if a and b and a == b:
            return a
    return None
