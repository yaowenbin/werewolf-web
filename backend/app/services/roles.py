import random
from typing import List, Dict, Optional

from .board_config import DEFAULT_BOARD_KEY, get_role_pool

# 角色设定：将三国人物与狼人杀角色绑定
# 狼人 (Werewolf), 预言家 (Seer), 女巫 (Witch), 猎人 (Hunter), 村民 (Villager)

CHARACTERS = [
    {"name": "曹操", "personality": "雄才大略，多疑，深谋远虑，说话带有霸气。", "tags": ["君主", "武将"]},
    {"name": "刘备", "personality": "仁德，谦逊，以德服人，说话温和但坚定。", "tags": ["君主", "游侠"]},
    {"name": "孙权", "personality": "稳重，平衡各方，果断，说话不卑不亢。", "tags": ["君主", "谋士"]},
    {"name": "诸葛亮", "personality": "机智过人，运筹帷幄，说话条理清晰，常用‘亮以为...’。", "tags": ["谋士", "文臣"]},
    {"name": "关羽", "personality": "忠义正直，孤傲，说话简练有力。", "tags": ["武将"]},
    {"name": "张飞", "personality": "豪爽粗犷，正直，说话大嗓门，直来直去。", "tags": ["武将"]},
    {"name": "周瑜", "personality": "才华横溢，自信，说话带有几分傲气。", "tags": ["武将", "谋士"]},
    {"name": "吕布", "personality": "勇武过人，但易受挑拨，说话直白有力。", "tags": ["武将", "游侠"]},
]

# 默认八人板身份池，与 board_config.standard_8 同步（供测试与旧代码引用）
ROLES = get_role_pool(DEFAULT_BOARD_KEY)

def assign_roles(characters: List[Dict], roles: List[str]) -> List[Dict]:
    """随机分配角色给武将"""
    random.shuffle(roles)
    assigned = []
    for char, role in zip(characters, roles):
        player = char.copy()
        player["role"] = role
        player["alive"] = True
        assigned.append(player)
    return assigned

def get_role_prompt(
    name: str, personality: str, role: str, tags: Optional[List[str]] = None
) -> str:
    """生成每个玩家的系统提示词"""
    role_descriptions = {
      "狼人": "你的目标是杀掉所有平民和神职人员。每晚你可以和同伴商量杀掉一人。白天要伪装成好人。",
      "预言家": "你的目标是帮助好人找出狼人。每晚你可以查验一名玩家的身份（好人或狼人）。",
      "女巫": "你有一瓶灵药（救人）和一瓶毒药（毒人）。每晚你可以选择使用其中之一。",
      "猎人": "如果你被杀或被投票处死，你可以开枪带走一名玩家。",
      "村民": "你没有任何特殊技能，但你的投票至关重要。请通过观察和逻辑分析找出狼人。"
    }

    prompt = f"你现在是三国时代的人物【{name}】。\n"
    prompt += f"你的性格特点是：{personality}\n"
    if tags:
        prompt += f"你在幕前的人设标签：{'、'.join(tags)}（仅作说话风格，勿当狼人杀身份泄露）。\n"
    prompt += f"你在狼人杀游戏中的身份是：【{role}】。\n"
    prompt += f"你的任务：{role_descriptions.get(role, '')}\n"
    prompt += "请始终保持你的武将性格进行对话。在讨论环节，请输出你的分析过程。"
    return prompt
