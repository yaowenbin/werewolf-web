/** 与后端 game_phases / 功能任务书附录二 对齐的展示名 */
export const PHASE_LABELS: Record<string, string> = {
  night_wolf: '夜 · 狼踪',
  night_witch: '夜 · 灵药',
  night_seer: '夜 · 识破',
  dawn: '晨 · 钟鼓',
  discussion: '昼 · 公议',
  vote: '昼 · 票决',
  hunter_shoot: '猎人 · 临终箭',
  last_words: '遗言',
  game_over: '终局',
}

export function phaseLabel(phase: string | undefined | null): string {
  if (!phase) return '待命'
  return PHASE_LABELS[phase] ?? phase
}
