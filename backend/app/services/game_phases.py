"""
对局阶段枚举（与《功能任务书》附录二一致），供引擎与前端展示。
"""

# 附录二 · WAITING_PLAYER.phase / STATE_UPDATE.phase
NIGHT_WOLF = "night_wolf"
NIGHT_WITCH = "night_witch"
NIGHT_SEER = "night_seer"
DAWN = "dawn"
DISCUSSION = "discussion"
VOTE = "vote"
HUNTER_SHOOT = "hunter_shoot"  # 白昼放逐或夜间中刀后的开枪（与 D-3 WAITING_PLAYER.phase 扩展一致）
LAST_WORDS = "last_words"
GAME_OVER = "game_over"
