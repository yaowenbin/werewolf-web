/**
 * - 未设 VITE_API_BASE_URL 时：开发模式下 HTTP 走 Vite 代理 `/api`；WebSocket **直连后端**（见 getWsGameUrl）。
 * - 生产 / 前后端分离：设置 VITE_API_BASE_URL，例如 https://api.example.com
 */
export function getApiBase(): string {
  const v = import.meta.env.VITE_API_BASE_URL?.trim()
  return v ? v.replace(/\/$/, '') : ''
}

function backendPort(): string {
  return (import.meta.env.VITE_BACKEND_PORT || '8000').replace(/\/$/, '')
}

/** WebSocket 对局端点（与 FastAPI /ws/game 一致） */
export function getWsGameUrl(): string {
  const base = getApiBase()
  if (base) {
    const u = new URL(base.startsWith('http') ? base : `http://${base}`)
    const wsProto = u.protocol === 'https:' ? 'wss:' : 'ws:'
    return `${wsProto}//${u.host}/ws/game`
  }
  // 开发时直连后端：Vite 对 ws 的 http-proxy 在 Windows 等环境下易握手失败
  if (import.meta.env.DEV) {
    const host = (import.meta.env.VITE_WS_HOST || '127.0.0.1').trim()
    return `ws://${host}:${backendPort()}/ws/game`
  }
  // build 后静态托管：由 Nginx/Caddy 等同源转发 /ws，或必须配置 VITE_API_BASE_URL
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${proto}//${window.location.host}/ws/game`
}

export function apiUrl(path: string): string {
  const p = path.startsWith('/') ? path : `/${path}`
  const base = getApiBase()
  return base ? `${base}${p}` : p
}
