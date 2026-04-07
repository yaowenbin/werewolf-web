<template>
  <div
    class="flex min-h-screen flex-col bg-gradient-to-b from-felt via-felt-panel to-felt text-cream selection:bg-gold/30"
  >
    <div
      class="pointer-events-none fixed inset-0 opacity-[0.22]"
      style="
        background-image: radial-gradient(ellipse 120% 80% at 50% -20%, rgba(201, 162, 39, 0.08), transparent 55%),
          url('data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%2240%22 height=%2240%22%3E%3Cfilter id=%22n%22%3E%3CfeTurbulence type=%22fractalNoise%22 baseFrequency=%220.9%22 numOctaves=%222%22 stitchTiles=%22stitch%22/%3E%3C/filter%3E%3Crect width=%22100%25%22 height=%22100%25%22 filter=%22url(%23n)%22 opacity=%220.06%22/%3E%3C/svg%3E');
      "
    />

    <header
      class="relative z-10 mx-auto mb-6 flex max-w-7xl flex-col items-start justify-between gap-6 border-b border-gold/15 px-4 pb-6 pt-6 md:flex-row md:items-end md:px-8"
    >
      <div>
        <p class="mb-1 flex flex-wrap items-center gap-2 text-xs text-cream-muted">
          <span class="tracking-widest text-gold-muted">八人局 · 昼夜交替</span>
          <span
            v-if="store.modelMode === 'stub'"
            class="rounded border border-amber-600/40 bg-amber-950/40 px-2 py-0.5 text-[10px] font-medium text-amber-100/95"
          >演习模式</span>
          <span
            v-else-if="store.modelMode === 'live'"
            class="rounded border border-jade-light/35 bg-jade/25 px-2 py-0.5 text-[10px] font-medium text-jade-light"
          >实盘模型</span>
        </p>
        <h1
          class="font-display text-4xl leading-tight tracking-[0.08em] text-cream md:text-5xl"
        >
          三国狼人杀
        </h1>
        <p class="mt-2 max-w-md text-sm leading-relaxed text-cream-muted">
          白天公议、投票放逐，夜里暗流涌动。案上为当前阶段与八阵武将。
        </p>
      </div>

      <div class="flex w-full flex-col gap-3 sm:flex-row sm:items-stretch sm:justify-end md:w-auto">
        <!-- 阶段条：当前一步 -->
        <div
          class="flex min-w-[220px] flex-col justify-center rounded-xl border px-4 py-3 shadow-felt-inset backdrop-blur-md transition-shadow duration-300"
          :class="
            store.waitingPlayer
              ? 'border-gold/45 bg-felt-lift/90 shadow-[0_0_28px_rgba(201,162,39,0.18)] ring-1 ring-gold/30'
              : 'border-gold/20 bg-felt-panel/85'
          "
        >
          <p class="text-[11px] uppercase tracking-wider text-gold-muted">现在进行到哪一步</p>
          <p class="font-semibold tracking-wide text-gold">{{ phaseDisplay }}</p>
          <p class="mt-1 text-xs text-cream-muted">
            第 <span class="font-medium text-cream">{{ store.day }}</span> 天
            <span
              v-if="store.isPaused"
              class="ml-2 rounded border border-cream/15 bg-black/25 px-1.5 py-0.5 text-[10px] text-cream-muted"
            >已暂停</span>
          </p>
        </div>
        <button
          type="button"
          class="rounded-xl border border-gold/35 bg-gold/10 px-5 py-3 text-sm font-medium text-gold shadow-sm transition hover:border-gold hover:bg-gold/20 hover:text-cream focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold/60"
          @click="openRoster"
        >
          群英入幕
        </button>
      </div>
    </header>

    <main
      class="relative z-10 mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 gap-8 px-4 lg:grid-cols-12 lg:px-8"
      :class="mainBottomPad"
    >
      <!-- 武将牌阵 + 战报（上牌区、下信息区，避免底栏叠在记录上） -->
      <div
        class="space-y-6 rounded-2xl border border-gold/12 bg-felt-panel/50 p-4 shadow-card backdrop-blur-sm ring-1 ring-white/5 md:p-6 lg:col-span-8"
      >
        <div class="flex items-end justify-between gap-4 border-b border-gold/15 pb-3">
          <div>
            <p class="text-[11px] font-medium uppercase tracking-[0.2em] text-gold-muted">阵前</p>
            <p class="font-display text-xl tracking-wide text-cream">武将牌</p>
          </div>
          <p class="max-w-[14rem] text-right text-[11px] leading-snug text-cream-muted">
            侧栏连局、选扮演角色后再开局
          </p>
        </div>
        <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 md:gap-4">
          <div
            v-for="player in store.players"
            :key="player.name"
            class="group relative aspect-[3/4] overflow-hidden rounded-lg border-2 transition duration-300 ease-out hover:-translate-y-0.5 hover:shadow-[0_16px_36px_rgba(0,0,0,0.45)]"
            :class="[
              player.alive
                ? 'border-gold/30 bg-felt-lift shadow-card'
                : 'border-cream/5 bg-black/30 opacity-[0.72] grayscale',
              cardRingClass(player),
            ]"
          >
            <div
              class="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-gold/5 opacity-90"
            />
            <div class="absolute inset-0">
              <img
                v-if="player.portrait_url"
                :src="player.portrait_url"
                alt=""
                class="h-full w-full object-cover opacity-95 transition duration-700 group-hover:scale-[1.03]"
              />
              <div
                v-else
                class="flex h-full w-full flex-col items-center justify-center bg-felt-lift"
              >
                <span class="font-display select-none text-5xl text-cream/15 md:text-6xl">
                  {{ player.name.charAt(0) }}
                </span>
                <span class="mt-2 text-[10px] text-cream-muted">暂无画像</span>
              </div>
            </div>

            <div class="absolute left-2 right-2 top-2 z-10 flex flex-wrap gap-1">
              <span
                v-for="tag in (player.tags || ['群雄']).slice(0, 3)"
                :key="tag"
                class="rounded border border-gold/25 bg-black/45 px-1.5 py-0.5 text-[9px] text-cream/90 backdrop-blur-sm"
              >{{ tag }}</span>
            </div>

            <div
              v-if="!player.alive"
              class="absolute inset-0 z-20 flex items-center justify-center bg-black/55 backdrop-blur-[2px]"
            >
              <span
                class="rotate-[-8deg] border-2 border-gold/70 bg-seal/90 px-2.5 py-1 font-display text-xl text-cream shadow-lg"
              >陨</span>
            </div>

            <div
              class="absolute bottom-0 left-0 right-0 z-10 bg-gradient-to-t from-black via-black/75 to-transparent p-3 pt-12"
            >
              <div class="text-sm font-semibold text-cream drop-shadow-md">{{ player.name }}</div>
              <div class="mt-0.5 line-clamp-2 text-[10px] leading-snug text-cream-muted">
                {{ player.personality }}
              </div>
            </div>
          </div>
        </div>

        <!-- 战报（滚动区内为底栏预留 padding，避免最后一行被遮住） -->
        <div
          class="overflow-hidden rounded-xl border border-gold/20 bg-black/20 shadow-[inset_0_1px_0_rgba(255,255,255,0.06)] backdrop-blur-md"
        >
          <div
            class="flex flex-col gap-3 border-b border-gold/15 bg-gradient-to-r from-gold/10 via-transparent to-transparent px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
          >
            <div class="flex items-baseline gap-2">
              <span class="font-display text-base tracking-wide text-cream">对局记录</span>
              <span class="text-[10px] text-cream-muted">可滚动</span>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <button
                type="button"
                class="rounded-full border px-3 py-1 text-[10px] font-medium transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold/50"
                :class="
                  showLogSystem
                    ? 'border-gold/50 bg-gold/15 text-gold'
                    : 'border-cream/15 bg-black/20 text-cream-muted hover:border-gold/30'
                "
                @click="showLogSystem = !showLogSystem"
              >
                仲裁
              </button>
              <button
                type="button"
                class="rounded-full border px-3 py-1 text-[10px] font-medium transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold/50"
                :class="
                  showLogSpeech
                    ? 'border-gold/50 bg-gold/15 text-gold'
                    : 'border-cream/15 bg-black/20 text-cream-muted hover:border-gold/30'
                "
                @click="showLogSpeech = !showLogSpeech"
              >
                公议
              </button>
              <button
                type="button"
                class="rounded-full border px-3 py-1 text-[10px] font-medium transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold/50"
                :class="
                  showLogThought
                    ? 'border-jade-light/50 bg-jade/25 text-jade-light'
                    : 'border-cream/15 bg-black/20 text-cream-muted hover:border-jade/35'
                "
                @click="showLogThought = !showLogThought"
              >
                心迹
              </button>
              <span class="ml-1 text-[10px] tabular-nums text-cream-muted"
                >{{ filteredMessages.length }} / {{ store.messages.length }} 条</span
              >
            </div>
          </div>
          <div
            ref="logContainer"
            class="scroll-on-felt max-h-[min(420px,calc(100vh-18rem))] min-h-[240px] space-y-4 overflow-y-auto overscroll-contain p-4"
            :class="store.waitingPlayer ? 'pb-52 sm:pb-48' : ''"
            :style="
              store.waitingPlayer
                ? { scrollPaddingBottom: '13rem' }
                : undefined
            "
          >
            <div
              v-if="store.messages.length > 0 && filteredMessages.length === 0"
              class="py-12 text-center text-sm text-cream-muted"
            >
              当前筛选下没有记录，请打开上方「仲裁 / 公议 / 心迹」胶囊。
            </div>
            <div v-for="(msg, i) in filteredMessages" :key="i" class="flex flex-col gap-1">
              <template v-if="msg.type === 'SYSTEM'">
                <div class="flex justify-center py-1">
                  <p
                    class="max-w-[95%] rounded-lg border px-3 py-2 text-center text-xs leading-relaxed text-cream/95"
                    :class="
                      systemEventHighlight(msg.content)
                        ? 'border-amber-500/40 bg-amber-950/35 shadow-[0_0_20px_rgba(245,158,11,0.08)]'
                        : 'border-gold/25 bg-felt-lift/80'
                    "
                  >
                    {{ msg.content }}
                  </p>
                </div>
              </template>
              <template v-else>
                <div
                  :class="[
                    'max-w-[90%] rounded-lg border px-3 py-2.5 text-sm leading-relaxed shadow-sm',
                    msg.type === 'THOUGHT'
                      ? 'ml-auto border-jade-light/35 bg-jade/20 text-cream'
                      : 'mr-auto border-gold/20 bg-felt-lift/90 text-cream',
                  ]"
                >
                  <div class="mb-1 flex items-baseline gap-2">
                    <span
                      class="text-xs font-semibold"
                      :class="msg.type === 'THOUGHT' ? 'text-jade-light' : 'text-gold'"
                    >{{ msg.sender }}</span>
                    <span class="text-[10px] text-cream-muted">{{
                      msg.type === 'THOUGHT' ? '心迹' : '公议'
                    }}</span>
                  </div>
                  <p class="text-cream/95">{{ msg.content }}</p>
                </div>
              </template>
            </div>
            <div
              v-if="store.messages.length === 0"
              class="flex h-full flex-col items-center justify-center gap-2 py-20 text-sm text-cream-muted"
            >
              <span class="font-display text-lg text-gold/60">虚席以待</span>
              <p class="max-w-xs text-center text-xs leading-relaxed">
                先点右侧「连上战局」，再开一局；或打开「群英入幕」整理武将名册。
              </p>
            </div>
          </div>
        </div>
      </div>

      <!-- 侧栏：本局机要（卷轴浅色区，与暗色对局台对比） -->
      <div class="space-y-5 lg:col-span-4">
        <div
          class="rounded-xl border border-ink/10 bg-gradient-to-b from-paper via-paper to-paper-deep p-6 shadow-scroll ring-1 ring-black/5"
        >
          <h3 class="font-display text-xl tracking-wide text-seal-dark">开局与暂停</h3>
          <p class="mt-1 text-xs leading-relaxed text-ink-muted">
            先连上战局，再点「开启天下局」。中途可暂停省对话次数。
          </p>

          <div class="mt-6 space-y-3">
            <button
              type="button"
              class="w-full rounded-lg border py-3 text-sm font-medium transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-jade/40"
              :class="
                store.isConnected
                  ? 'border-jade/45 bg-jade/12 text-jade shadow-sm'
                  : 'border-ink/12 bg-white/90 text-ink shadow-sm hover:border-jade/35 hover:bg-white'
              "
              @click="store.connect()"
              :disabled="store.isConnected"
            >
              {{ store.isConnected ? '已连上战局' : '连上战局' }}
            </button>

            <div>
              <label class="mb-1 block text-[11px] font-medium text-ink-muted"
                >你来扮演谁（白昼要亲自打字）</label
              >
              <select
                v-model="store.humanPlayerName"
                :disabled="store.isPlaying"
                class="w-full rounded-lg border border-ink/12 bg-white/95 py-2.5 pl-3 pr-2 text-sm text-ink shadow-inner outline-none transition focus:border-gold/50 focus:ring-2 focus:ring-gold/20"
              >
                <option value="">我只旁观，不扮演任何人</option>
                <option v-for="n in store.rosterNames" :key="n" :value="n">{{ n }}</option>
              </select>
            </div>

            <label class="flex cursor-pointer items-center gap-2 text-xs text-ink-muted">
              <input
                v-model="stepModeOn"
                type="checkbox"
                class="rounded border-ink/25 text-jade focus:ring-jade/40"
                :disabled="store.isPlaying"
              />
              一步再演（每次模型前须点「下一步」）
            </label>
            <div>
              <label class="mb-1 block text-[11px] text-ink-muted"
                >本局模型调用上限（留空不限制；服务端可用 GAME_MAX_LLM_CALLS）</label
              >
              <input
                v-model="maxLlmCallsRaw"
                type="text"
                inputmode="numeric"
                placeholder="留空不限制"
                :disabled="store.isPlaying"
                class="w-full rounded-lg border border-ink/12 bg-white/95 px-3 py-2 text-sm text-ink shadow-inner outline-none transition focus:border-gold/50 focus:ring-2 focus:ring-gold/20"
              />
            </div>

            <button
              type="button"
              class="w-full rounded-lg bg-gradient-to-b from-gold to-gold-muted py-3.5 text-sm font-semibold text-felt shadow-md transition hover:brightness-105 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold disabled:cursor-not-allowed disabled:from-paper-dim disabled:to-paper-dim disabled:text-ink-muted"
              @click="startWithOptions"
              :disabled="!store.isConnected || store.isPlaying"
            >
              开启天下局
            </button>

            <button
              v-if="store.stepWaiting"
              type="button"
              class="w-full rounded-lg border-2 border-amber-700/50 bg-amber-100 py-3 text-sm font-semibold text-amber-950 shadow-sm transition hover:bg-amber-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-600/50"
              @click="store.stepNextModel()"
            >
              下一步模型（步进）
            </button>

            <button
              type="button"
              class="w-full rounded-lg border border-ink/12 py-2.5 text-xs text-ink-muted transition hover:bg-white/90 disabled:opacity-30"
              :disabled="!store.isPlaying"
              @click="store.surrenderGame()"
            >
              放弃本局
            </button>

            <div class="grid grid-cols-2 gap-2">
              <button
                type="button"
                class="rounded-lg border border-ink/12 py-2.5 text-xs text-ink-muted transition hover:bg-white/90 disabled:opacity-30"
                @click="store.pauseGame()"
                :disabled="!store.isPlaying || store.isPaused"
              >暂停</button>
              <button
                type="button"
                class="rounded-lg border border-jade/35 py-2.5 text-xs font-medium text-jade transition hover:bg-jade/5 disabled:opacity-30"
                @click="store.resumeGame()"
                :disabled="!store.isPlaying || !store.isPaused"
              >继续</button>
            </div>
          </div>

          <div class="mt-6 border-t border-ink/10 pt-5">
            <div class="mb-2 flex justify-between text-[11px] font-medium text-ink-muted">
              <span>存活</span>
              <span class="tabular-nums text-ink">{{ store.aliveCount }} / {{ store.players.length || '—' }}</span>
            </div>
            <div class="h-2 w-full overflow-hidden rounded-full bg-paper-dim shadow-inner">
              <div
                class="h-full rounded-full bg-gradient-to-r from-jade to-jade-light transition-all duration-700"
                :style="{ width: pctAlive + '%' }"
              />
            </div>
          </div>
        </div>

        <!-- C-5：本局规则摘要 -->
        <div
          class="rounded-xl border border-ink/10 bg-white/70 p-5 text-xs leading-relaxed text-ink-muted shadow-scroll ring-1 ring-black/5"
        >
          <h4 class="mb-2 font-display text-base text-ink">这一局有哪些身份</h4>
          <p v-if="roleSummary" class="mb-3 text-[13px] font-medium text-ink">{{ roleSummary }}</p>
          <p v-else class="mb-3">连上战局后会自动显示本局身份配置。</p>
          <p class="border-l-2 border-seal/50 pl-3 text-[11px] text-ink">
            <span class="font-medium">胜：</span>狼全灭则好人胜；好人存活数 ≤ 狼存活数则狼人胜。
          </p>
          <p v-if="store.lastNightSummary" class="mt-3 border-t border-ink/8 pt-3 text-[11px]">
            <span class="text-ink-muted">昨夜纪要：</span>{{ store.lastNightSummary }}
          </p>
        </div>

        <div class="rounded-lg border border-transparent px-1 text-[11px] leading-relaxed text-cream-muted">
          <p>· 武将可带标签；能自己写，也能抽卡入库。</p>
          <p>· 开局需要恰好 8 个不重复的名字；不够或重复时，会提示原因，不会强行开局。</p>
        </div>
      </div>
    </main>

    <!-- 轮到你输入（发言或投票） -->
    <div
      v-if="store.waitingPlayer"
      class="fixed bottom-0 left-0 right-0 z-50 border-t border-gold/35 bg-felt-panel/95 px-4 py-4 shadow-[0_-12px_48px_rgba(0,0,0,0.55)] backdrop-blur-xl md:px-10"
    >
      <div class="mx-auto flex max-w-3xl flex-col gap-3 md:flex-row md:items-end">
        <div class="min-w-0 flex-1">
          <p class="mb-1 text-xs font-semibold tracking-wide text-gold">
            <span v-if="store.waitingPlayer.phase === 'vote'">投票放逐 · {{ store.waitingPlayer.playerName }}</span>
            <span v-else-if="store.waitingPlayer.phase === 'hunter_shoot'">猎人开枪 · {{ store.waitingPlayer.playerName }}</span>
            <span v-else-if="store.waitingPlayer.phase === 'last_words'">遗言 · {{ store.waitingPlayer.playerName }}</span>
            <span v-else>轮到你发言 · {{ store.waitingPlayer.playerName }}</span>
          </p>
          <p class="mb-2 text-[11px] text-cream-muted">{{ store.waitingPlayer.prompt }}</p>
          <textarea
            v-model="pendingSpeech"
            rows="3"
            class="w-full resize-none rounded-lg border border-gold/25 bg-black/35 p-3 text-sm text-cream placeholder:text-cream-muted/60 outline-none ring-0 transition focus:border-gold/50 focus:ring-2 focus:ring-gold/25"
            :placeholder="waitingPlaceholder"
          />
        </div>
        <button
          type="button"
          @click="submitSpeech"
          class="shrink-0 rounded-lg bg-gradient-to-b from-gold to-gold-muted px-8 py-3 text-sm font-semibold text-felt shadow-md transition hover:brightness-105 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold"
        >
          送出
        </button>
      </div>
    </div>

    <!-- 群英入幕 -->
    <div
      v-if="showRoster"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4 backdrop-blur-md"
      role="dialog"
      aria-modal="true"
      aria-labelledby="roster-title"
    >
      <div
        class="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-xl border border-gold/25 bg-gradient-to-b from-paper to-paper-deep p-6 shadow-[0_24px_80px_rgba(0,0,0,0.5)] ring-2 ring-gold/15"
      >
        <h2 id="roster-title" class="font-display text-2xl tracking-wide text-seal-dark">群英入幕</h2>
        <p class="mt-1 text-xs text-ink-muted">在这里加减本局要出场的武将；开局需要 8 人。</p>

        <div class="mt-5 flex gap-2 rounded-lg bg-paper-dim/80 p-1">
          <button
            type="button"
            class="flex-1 rounded-md py-2 text-xs font-medium transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold/50"
            :class="
              recruitTab === 'custom'
                ? 'bg-seal text-paper shadow-sm'
                : 'text-ink-muted hover:bg-white/60'
            "
            @click="recruitTab = 'custom'"
          >自拟</button>
          <button
            type="button"
            class="flex-1 rounded-md py-2 text-xs font-medium transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold/50"
            :class="
              recruitTab === 'draw'
                ? 'bg-seal text-paper shadow-sm'
                : 'text-ink-muted hover:bg-white/60'
            "
            @click="recruitTab = 'draw'"
          >抽卡</button>
        </div>

        <div v-if="recruitTab === 'custom'" class="mt-4 space-y-3">
          <div>
            <label class="mb-1 block text-[11px] text-ink-muted">名号</label>
            <input
              v-model="newChar.name"
              type="text"
              class="w-full rounded-lg border border-ink/12 bg-white/95 px-3 py-2 text-sm shadow-inner outline-none focus:border-gold/45 focus:ring-2 focus:ring-gold/15"
            />
          </div>
          <div>
            <label class="mb-1 block text-[11px] text-ink-muted">性格、说话风格</label>
            <textarea
              v-model="newChar.personality"
              rows="3"
              class="w-full rounded-lg border border-ink/12 bg-white/95 px-3 py-2 text-sm shadow-inner outline-none focus:border-gold/45 focus:ring-2 focus:ring-gold/15"
            />
          </div>
          <div>
            <label class="mb-1 block text-[11px] text-ink-muted">标签（逗号分隔）</label>
            <input
              v-model="newChar.tagsStr"
              type="text"
              placeholder="谋士, 文臣"
              class="w-full rounded-lg border border-ink/12 bg-white/95 px-3 py-2 text-sm shadow-inner outline-none focus:border-gold/45 focus:ring-2 focus:ring-gold/15"
            />
          </div>
          <button
            type="button"
            class="w-full rounded-lg bg-seal py-3 text-sm font-medium text-paper shadow-md transition hover:bg-seal-dark"
            @click="addCharCustom"
          >入册</button>
        </div>

        <div v-else class="mt-4 space-y-3">
          <p class="text-[11px] text-ink-muted">可选标签筛选；不选则从全池抽。</p>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="t in tagPresets"
              :key="t"
              type="button"
              class="rounded border px-2 py-1 text-[10px] transition"
              :class="
                drawTags.includes(t)
                  ? 'border-seal bg-seal/10 text-seal-dark'
                  : 'border-ink/10 text-ink-muted'
              "
              @click="toggleDrawTag(t)"
            >{{ t }}</button>
          </div>
          <div>
            <label class="mb-1 block text-[11px] text-ink-muted">张数</label>
            <input
              v-model.number="drawCount"
              type="number"
              min="1"
              max="5"
              class="w-full rounded-lg border border-ink/12 bg-white/95 px-3 py-2 text-sm shadow-inner outline-none focus:border-jade/45 focus:ring-2 focus:ring-jade/15"
            />
          </div>
          <button
            type="button"
            class="w-full rounded-lg border border-jade/40 bg-jade/12 py-3 text-sm font-medium text-jade shadow-sm transition hover:bg-jade/18"
            @click="drawRandomAction"
          >抽取并入册</button>
        </div>

        <div class="mt-6 border-t border-ink/10 pt-4">
          <p class="mb-2 text-[11px] text-ink-muted">名册 · 淘汰</p>
          <ul class="max-h-40 space-y-2 overflow-y-auto">
            <li
              v-for="p in rosterList"
              :key="p.name"
              class="flex items-center justify-between gap-2 rounded-lg border border-ink/10 bg-white/80 px-2 py-2 text-xs shadow-sm"
            >
              <span class="truncate text-ink">{{ p.name }}</span>
              <span class="truncate text-[10px] text-ink-muted">{{ (p.tags || []).join('、') }}</span>
              <button
                type="button"
                :disabled="store.isPlaying"
                class="shrink-0 text-[10px] text-seal disabled:opacity-30"
                @click="retireOne(p.name)"
              >淘汰</button>
            </li>
          </ul>
        </div>

        <button
          type="button"
          class="mt-5 w-full rounded-lg border border-ink/12 py-2.5 text-xs font-medium text-ink-muted transition hover:bg-white/80"
          @click="showRoster = false"
        >
          关闭
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, computed, onMounted } from 'vue'
import { useGameStore } from '../stores/game'
import { apiUrl } from '@/api-base'
import { phaseLabel } from '@/lib/phaseLabels'

const store = useGameStore()
const logContainer = ref<HTMLElement | null>(null)
const showRoster = ref(false)
const recruitTab = ref<'custom' | 'draw'>('custom')
const tagPresets = ref<string[]>([])
const drawTags = ref<string[]>([])
const drawCount = ref(1)
const pendingSpeech = ref('')
const stepModeOn = ref(false)
const maxLlmCallsRaw = ref('')
const showLogSystem = ref(true)
const showLogSpeech = ref(true)
const showLogThought = ref(true)

const newChar = ref({ name: '', personality: '', tagsStr: '群雄' })

const rosterList = computed(() => store.players)

const filteredMessages = computed(() =>
  store.messages.filter((m) => {
    if (m.type === 'SYSTEM' && !showLogSystem.value) return false
    if (m.type === 'SPEECH' && !showLogSpeech.value) return false
    if (m.type === 'THOUGHT' && !showLogThought.value) return false
    return true
  }),
)

/** 底栏固定时抬高整页底部，避免主栏最后一屏被挡住 */
const mainBottomPad = computed(() =>
  store.waitingPlayer ? 'pb-[min(22rem,42vh)] sm:pb-52' : 'pb-32',
)

const pctAlive = computed(() => {
  const n = store.players.length
  if (!n) return 0
  return (store.aliveCount / n) * 100
})

const phaseDisplay = computed(() => {
  if (!store.isPlaying && store.gamePhase === 'idle') return '未开局'
  return phaseLabel(store.gamePhase)
})

const roleSummary = computed(() => {
  const m = store.boardMeta
  if (!m?.roles?.length) return ''
  const counts: Record<string, number> = {}
  for (const r of m.roles) {
    counts[r] = (counts[r] || 0) + 1
  }
  return Object.entries(counts)
    .map(([k, v]) => `${k} ×${v}`)
    .join(' · ')
})

const waitingPlaceholder = computed(() => {
  if (store.waitingPlayer?.phase === 'vote') {
    return '只填一个武将姓名，须与牌上完全一致；弃权可写「弃」'
  }
  if (store.waitingPlayer?.phase === 'hunter_shoot') {
    return '填要带走的存活武将姓名；放弃开枪可写「弃」'
  }
  if (store.waitingPlayer?.phase === 'last_words') {
    return '写下你的遗言（全场可见）…'
  }
  return '写下你在这轮公议里要说的话…'
})

function systemEventHighlight(content: string) {
  const keys = [
    '昨夜离场',
    '平安夜',
    '逐出城外',
    '临终一箭',
    '天下大势已定',
    '本局因模型',
    '放弃结束',
    '演习模式',
    '一步再演',
    '模型调用上限',
  ]
  return keys.some((k) => content.includes(k))
}

function startWithOptions() {
  const raw = maxLlmCallsRaw.value.trim()
  let maxLlm: number | undefined
  if (raw !== '') {
    const n = parseInt(raw, 10)
    if (Number.isFinite(n) && n > 0) maxLlm = n
  }
  store.startGame({
    stepMode: stepModeOn.value,
    maxLlmCalls: maxLlm,
  })
}

function cardRingClass(player: { alive: boolean; tags?: string[] }) {
  if (!player.alive) return 'border-cream/5'
  const t = (player.tags && player.tags[0]) || '群雄'
  const map: Record<string, string> = {
    君主: 'ring-2 ring-amber-400/35',
    武将: 'ring-2 ring-red-500/30',
    谋士: 'ring-2 ring-violet-400/35',
    文臣: 'ring-2 ring-sky-400/30',
    游侠: 'ring-2 ring-emerald-400/35',
    群雄: 'ring-1 ring-gold/20',
  }
  return map[t] || map.群雄
}

watch(
  () => [store.messages.length, filteredMessages.value.length, showLogSystem.value, showLogSpeech.value, showLogThought.value] as const,
  () => {
    setTimeout(() => {
      if (logContainer.value) {
        logContainer.value.scrollTop = logContainer.value.scrollHeight
      }
    }, 50)
  },
)

watch(
  () => store.waitingPlayer,
  () => {
    setTimeout(() => {
      if (logContainer.value) {
        logContainer.value.scrollTop = logContainer.value.scrollHeight
      }
    }, 80)
  },
)

async function loadTagPresets() {
  try {
    const r = await fetch(apiUrl('/api/characters/meta/tag-presets'))
    if (r.ok) tagPresets.value = await r.json()
  } catch (e) {
    console.error(e)
  }
}

function openRoster() {
  showRoster.value = true
  loadTagPresets()
}

function toggleDrawTag(t: string) {
  const i = drawTags.value.indexOf(t)
  if (i >= 0) drawTags.value.splice(i, 1)
  else drawTags.value.push(t)
}

function tagsFromStr(s: string): string[] {
  const t = s.split(/[,，、]/).map((x) => x.trim()).filter(Boolean)
  return t.length ? t : ['群雄']
}

async function addCharCustom() {
  if (!newChar.value.name?.trim() || !newChar.value.personality?.trim()) return
  const tags = tagsFromStr(newChar.value.tagsStr || '群雄')
  try {
    const res = await fetch(apiUrl('/api/characters/'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: newChar.value.name.trim(),
        personality: newChar.value.personality.trim(),
        tags,
      }),
    })
    if (res.ok) {
      newChar.value = { name: '', personality: '', tagsStr: '群雄' }
      await store.fetchPlayers()
    }
  } catch (e) {
    console.error(e)
  }
}

async function drawRandomAction() {
  try {
    const res = await fetch(apiUrl('/api/characters/draw'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        count: drawCount.value,
        tags: drawTags.value.length ? drawTags.value : null,
      }),
    })
    if (res.ok) await store.fetchPlayers()
  } catch (e) {
    console.error(e)
  }
}

async function retireOne(name: string) {
  if (store.isPlaying) return
  try {
    const enc = encodeURIComponent(name)
    const res = await fetch(apiUrl(`/api/characters/entry/${enc}`), { method: 'DELETE' })
    if (res.ok) await store.fetchPlayers()
  } catch (e) {
    console.error(e)
  }
}

function submitSpeech() {
  const t = pendingSpeech.value.trim()
  if (!t) return
  store.submitPlayerReply(t)
  pendingSpeech.value = ''
}

onMounted(() => {
  loadTagPresets()
  store.fetchBoardMeta()
  store.fetchModelMode()
})
</script>
