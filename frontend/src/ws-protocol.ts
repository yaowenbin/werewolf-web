/**
 * WebSocket 服务端 JSON 信封解析（与后端 send_json 结构一致）
 */
export interface ServerEnvelope {
  type: string
  data: unknown
}

export function parseServerEnvelope(raw: string): ServerEnvelope {
  let parsed: unknown
  try {
    parsed = JSON.parse(raw)
  } catch {
    throw new Error('服务端消息不是合法 JSON')
  }
  if (!parsed || typeof parsed !== 'object') {
    throw new Error('服务端消息格式无效')
  }
  const o = parsed as Record<string, unknown>
  if (typeof o.type !== 'string') {
    throw new Error('服务端消息缺少 type 字段')
  }
  return { type: o.type, data: o.data }
}
