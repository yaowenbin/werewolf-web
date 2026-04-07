/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string
  /** 开发模式 WebSocket 直连后端端口，默认 8000 */
  readonly VITE_BACKEND_PORT?: string
  /** 开发模式 WebSocket 直连主机；若 127.0.0.1 失败可改为 localhost */
  readonly VITE_WS_HOST?: string
}

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}

