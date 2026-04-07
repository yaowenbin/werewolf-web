import { describe, expect, it } from 'vitest'
import { shouldRevealThoughtToHuman } from './game-message-filters'

describe('shouldRevealThoughtToHuman', () => {
  it('无 audience 时全场逻辑可见', () => {
    expect(shouldRevealThoughtToHuman(undefined, '')).toBe(true)
    expect(shouldRevealThoughtToHuman([], '刘备')).toBe(true)
  })

  it('有 audience 时仅名单内真人可见', () => {
    expect(shouldRevealThoughtToHuman(['诸葛亮'], '刘备')).toBe(false)
    expect(shouldRevealThoughtToHuman(['诸葛亮'], '诸葛亮')).toBe(true)
    expect(shouldRevealThoughtToHuman(['诸葛亮'], '')).toBe(false)
  })
})
