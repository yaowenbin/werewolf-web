import { defineStore } from 'pinia'
import { apiUrl, getWsGameUrl } from '@/api-base'
import { parseServerEnvelope } from '@/ws-protocol'
import { shouldRevealThoughtToHuman } from '@/game-message-filters'

export interface Player {
  name: string
  role: string
  alive: boolean
  personality: string
  tags?: string[]
  portrait_url?: string | null
}

export interface WaitingPlayerPayload {
  playerName: string
  phase: string
  prompt: string
}

interface GameMessage {
  sender: string
  content: string
  role: string
  type: 'SPEECH' | 'THOUGHT' | 'SYSTEM'
  /** 若有值，仅扮演名单中包含的真人可见（如预言家查验） */
  audience?: string[]
}

export interface BoardMeta {
  boardKey: string
  playerCount: number
  roles: string[]
}

export const useGameStore = defineStore('game', {
  state: () => ({
    players: [] as Player[],
    messages: [] as GameMessage[],
    day: 1,
    /** 引擎阶段（附录二），未开局可为 idle */
    gamePhase: 'idle' as string,
    lastNightSummary: null as string | null,
    boardMeta: null as BoardMeta | null,
    isConnected: false,
    isPlaying: false,
    isPaused: false,
    /** A-2：服务端即将调用模型前会置 true，需点「下一步」放行 */
    stepWaiting: false,
    /** A-4：stub | live，连上后由 GET /api/game/model-mode 填充 */
    modelMode: '' as '' | 'stub' | 'live',
    humanPlayerName: '',
    waitingPlayer: null as WaitingPlayerPayload | null,
    socket: null as WebSocket | null,
  }),

  getters: {
    aliveCount: (state) => state.players.filter(p => p.alive).length,
    rosterNames: (state) => state.players.map(p => p.name),
  },

  actions: {
    async fetchBoardMeta() {
      try {
        const res = await fetch(apiUrl('/api/game/board'))
        if (res.ok) {
          this.boardMeta = (await res.json()) as BoardMeta
        }
      } catch (e) {
        console.error(e)
      }
    },

    async fetchModelMode() {
      try {
        const res = await fetch(apiUrl('/api/game/model-mode'))
        if (res.ok) {
          const j = (await res.json()) as { mode?: string }
          if (j.mode === 'stub' || j.mode === 'live') {
            this.modelMode = j.mode
          }
        }
      } catch (e) {
        console.error(e)
      }
    },

    async fetchPlayers() {
      try {
        const res = await fetch(apiUrl('/api/characters/'))
        if (res.ok) {
          const chars = await res.json()
          this.players = chars.map((c: Record<string, unknown>) => ({
            ...c,
            alive: true as boolean,
            role: '???',
            tags: Array.isArray(c.tags) ? (c.tags as string[]) : ['群雄'],
            portrait_url: c.portrait_url ?? null,
          })) as Player[]
        }
      } catch (err) {
        console.error(err)
      }
    },

    async connect() {
      if (this.socket) return
      try {
        const health = await fetch(apiUrl('/api/health'))
        if (!health.ok) {
          console.error('[对局] 服务未就绪，请稍后再试或检查是否已启动对局程序。', health.status)
          return
        }
      } catch (e) {
        console.error('[对局] 暂时连不上，请确认本机对局服务已启动后再点「连上战局」。', e)
        return
      }

      const url = getWsGameUrl()
      this.socket = new WebSocket(url)

      this.socket.onerror = () => {
        console.error('[对局] 实时通道连接失败，可刷新页面重试。', url)
      }

      this.socket.onopen = () => {
        this.isConnected = true
        this.fetchBoardMeta()
        this.fetchModelMode()
        this.fetchPlayers()
      }

      this.socket.onmessage = (event) => {
        let type: string
        let data: unknown
        try {
          ;({ type, data } = parseServerEnvelope(event.data))
        } catch (e) {
          console.error(e)
          return
        }
        switch (type) {
          case 'STATE_UPDATE': {
            const payload = data as {
              players: Player[]
              day: number
              phase?: string
              lastNightSummary?: string | null
            }
            this.players = payload.players
            this.day = payload.day
            this.isPlaying = true
            if (payload.phase != null && payload.phase !== '') {
              this.gamePhase = payload.phase
            }
            if ('lastNightSummary' in payload) {
              this.lastNightSummary = payload.lastNightSummary ?? null
            }
            break
          }
          case 'SPEECH':
            this.messages.push({ ...(data as object), type } as GameMessage)
            break
          case 'THOUGHT': {
            const d = data as {
              sender: string
              content: string
              role: string
              audience?: string[]
            }
            if (!shouldRevealThoughtToHuman(d.audience, this.humanPlayerName)) break
            this.messages.push({
              sender: d.sender,
              content: d.content,
              role: d.role,
              type: 'THOUGHT',
            })
            break
          }
          case 'SYSTEM':
            this.messages.push({
              sender: '仲裁者',
              content: data as string,
              type: 'SYSTEM',
              role: 'system',
            })
            break
          case 'GAME_CONTROL': {
            const ctl = data as { paused?: boolean; stepWaiting?: boolean }
            if (typeof ctl.paused === 'boolean') {
              this.isPaused = ctl.paused
            }
            if (typeof ctl.stepWaiting === 'boolean') {
              this.stepWaiting = ctl.stepWaiting
            }
            break
          }
          case 'WAITING_PLAYER': {
            const d = data as {
              playerName: string | null
              phase?: string | null
              prompt?: string | null
            }
            if (!d.playerName) {
              this.waitingPlayer = null
            } else {
              this.waitingPlayer = {
                playerName: d.playerName,
                phase: d.phase || '',
                prompt: d.prompt || '',
              }
            }
            break
          }
        }
      }

      this.socket.onclose = () => {
        this.isConnected = false
        this.isPaused = false
        this.stepWaiting = false
        this.waitingPlayer = null
        this.socket = null
      }
    },

    startGame(opts?: { stepMode?: boolean; maxLlmCalls?: number }) {
      if (!this.socket) return
      this.messages = []
      this.isPaused = false
      this.stepWaiting = false
      this.waitingPlayer = null
      this.gamePhase = 'idle'
      this.lastNightSummary = null
      const payload: Record<string, string | number | boolean> = { type: 'START' }
      const h = this.humanPlayerName.trim()
      if (h) payload.humanPlayerName = h
      if (opts?.stepMode) payload.stepMode = true
      if (opts?.maxLlmCalls != null && opts.maxLlmCalls > 0) {
        payload.maxLlmCalls = opts.maxLlmCalls
      }
      this.socket.send(JSON.stringify(payload))
    },

    pauseGame() {
      if (!this.socket || !this.isPlaying) return
      this.socket.send(JSON.stringify({ type: 'PAUSE' }))
    },

    resumeGame() {
      if (!this.socket) return
      this.socket.send(JSON.stringify({ type: 'RESUME' }))
    },

    submitPlayerReply(content: string) {
      if (!this.socket || !this.waitingPlayer) return
      this.socket.send(
        JSON.stringify({ type: 'PLAYER_REPLY', content: content.trim() }),
      )
    },

    stepNextModel() {
      if (!this.socket) return
      this.socket.send(JSON.stringify({ type: 'STEP_NEXT' }))
    },

    surrenderGame() {
      if (!this.socket || !this.isPlaying) return
      this.socket.send(JSON.stringify({ type: 'SURRENDER' }))
    },
  },
})
