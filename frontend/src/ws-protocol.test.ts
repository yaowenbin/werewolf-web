import { describe, expect, it } from 'vitest'
import { parseServerEnvelope } from './ws-protocol'

describe('parseServerEnvelope', () => {
  it('解析标准 STATE_UPDATE 信封', () => {
    const raw = JSON.stringify({
      type: 'STATE_UPDATE',
      data: { players: [], day: 2 },
    })
    expect(parseServerEnvelope(raw)).toEqual({
      type: 'STATE_UPDATE',
      data: { players: [], day: 2 },
    })
  })

  it('非法 JSON 时抛出', () => {
    expect(() => parseServerEnvelope('not-json')).toThrow('合法 JSON')
  })

  it('缺少 type 时抛出', () => {
    expect(() => parseServerEnvelope('{}')).toThrow('type')
  })
})
