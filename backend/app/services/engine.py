import json
import asyncio
import os
from typing import List, Dict, Optional, Callable, Tuple
# 修正导入路径，使其在 app 包内运行
from ..core_internal.agents import DialogAgent
from ..core_internal.message import Msg

from .board_config import DEFAULT_BOARD_KEY, get_role_pool
from .game_phases import (
    DAWN,
    DISCUSSION,
    GAME_OVER,
    HUNTER_SHOOT,
    LAST_WORDS,
    NIGHT_SEER,
    NIGHT_WITCH,
    NIGHT_WOLF,
    VOTE,
)
from .roles import CHARACTERS, assign_roles, get_role_prompt
from .utils import (
    check_winning,
    get_alive_player_names,
    find_player_by_name,
    normalize_character_row,
    normalize_vote_target,
    tally_votes,
    wolf_consensus_target,
)

class AsyncThreeKingdomsWerewolf:
    def __init__(
        self,
        model_client: object,
        emit_callback: Callable = None,
        human_player_name: Optional[str] = None,
        roster_rows: Optional[List[Dict]] = None,
        role_pool: Optional[List[str]] = None,
        board_key: str = DEFAULT_BOARD_KEY,
        *,
        step_mode: bool = False,
        max_llm_calls: int = 0,
        stub_mode: bool = False,
    ):
        self.model_client = model_client
        self.emit_callback = emit_callback # 用于向 WebSocket 发送消息的回调

        rp = list(role_pool) if role_pool is not None else get_role_pool(board_key)

        if roster_rows is not None:
            current_chars = [normalize_character_row(c) for c in roster_rows]
        else:
            # 从本地存储加载武将，如果没有则使用默认值（兼容旧入口）
            data_file = os.path.join(os.path.dirname(__file__), "../../data/characters.json")
            try:
                if os.path.exists(data_file):
                    with open(data_file, "r", encoding="utf-8") as f:
                        current_chars = [normalize_character_row(c) for c in json.load(f)]
                else:
                    current_chars = [normalize_character_row(c) for c in CHARACTERS]
            except Exception:
                current_chars = [normalize_character_row(c) for c in CHARACTERS]

        self.players = assign_roles(current_chars, list(rp))
        valid_names = {p["name"] for p in self.players}
        hn = (human_player_name or "").strip()
        self._human_rejected = bool(hn and hn not in valid_names)
        self.human_player_name: Optional[str] = hn if hn in valid_names else None
        self._human_reply_future: Optional[asyncio.Future] = None

        self.agents: Dict[str, DialogAgent] = {}
        self.moderator_name = "司马懿"
        self.day = 1
        self.killed_tonight = None  # 狼队共识刀口（结算前）
        self.poisoned_tonight = None
        self.witch_antidote_available = True
        self.witch_poison_available = True
        self._last_night_death_names: List[str] = []
        self.is_running = False
        self.paused: bool = False
        self._phase: str = DAWN
        self._last_night_summary: Optional[str] = None

        self._step_mode = bool(step_mode)
        self._max_llm_calls = max(0, int(max_llm_calls or 0))
        self._llm_calls_used = 0
        self._step_future: Optional[asyncio.Future] = None
        self._stub_mode = bool(stub_mode)

        self._init_agents()

    def set_paused(self, value: bool) -> None:
        """由 WebSocket 控制：暂停后引擎在检查点等待，不再发起新的 LLM 调用。"""
        self.paused = bool(value)

    async def wait_if_paused(self) -> None:
        while self.paused and self.is_running:
            await asyncio.sleep(0.15)

    def resolve_human_reply(self, text: str) -> None:
        fut = self._human_reply_future
        if fut and not fut.done():
            fut.set_result((text or "").strip() or "（沉默）")

    def resolve_step_next(self) -> None:
        """A-2：步进模式下放行下一通模型调用。"""
        fut = self._step_future
        if fut and not fut.done():
            fut.set_result(True)

    async def end_surrender(self) -> None:
        """玩家放弃本局（与 budget 文案区分）。"""
        if not self.is_running:
            return
        self.is_running = False
        await self.log_system("本局已放弃结束。", phase=GAME_OVER)

    async def _wait_player_reply_phase(
        self,
        player_name: str,
        phase: str,
        prompt: str,
        *,
        timeout: float,
        timeout_notice: str,
        timeout_fallback: str = "（沙漏已尽，暂且作罢。）",
    ) -> str:
        await self.emit(
            "WAITING_PLAYER",
            {"playerName": player_name, "phase": phase, "prompt": prompt},
        )
        loop = asyncio.get_event_loop()
        self._human_reply_future = loop.create_future()
        try:
            content = await asyncio.wait_for(self._human_reply_future, timeout=timeout)
        except asyncio.TimeoutError:
            content = timeout_fallback
            await self.log_system(timeout_notice)
        finally:
            self._human_reply_future = None
            await self.emit(
                "WAITING_PLAYER",
                {"playerName": None, "phase": None, "prompt": None},
            )
        return content

    async def _wait_human_speech(self, player_name: str, prompt: str) -> Msg:
        content = await self._wait_player_reply_phase(
            player_name,
            DISCUSSION,
            prompt,
            timeout=900.0,
            timeout_notice=f"{player_name} 思考过久，已用占位发言推进。",
        )
        return Msg(name=player_name, content=content, role="assistant")

    async def _wait_human_vote(self, player_name: str, alive_names: List[str]) -> str:
        content = await self._wait_player_reply_phase(
            player_name,
            VOTE,
            f"请写出你要放逐的武将姓名（须为存活者之一，且不能写自己）。当前存活：{', '.join(alive_names)}",
            timeout=300.0,
            timeout_notice=f"{player_name} 投票超时，视为弃权。",
            timeout_fallback="弃",
        )
        return (content or "").strip()

    async def _get_vote_from_player(
        self, player: Dict, alive_names: List[str]
    ) -> Optional[str]:
        name = player["name"]
        if self.human_player_name == name:
            raw = await self._wait_human_vote(name, alive_names)
            return normalize_vote_target(raw, alive_names, name)
        agent = self.agents[name]
        prompt = (
            f"公投放逐：你投票放逐哪位存活者？存活名单：{alive_names}。"
            f"你不能投自己（你是{name}）。只输出 JSON：{{\"target\":\"姓名\"}} 或 {{\"abstain\":true}}"
        )
        resp = await self._safe_reply(
            agent, Msg(name="系统", content=prompt, role="user")
        )
        try:
            data = self._parse_json(resp.content)
            if data.get("abstain"):
                return None
            tgt = data.get("target")
            if isinstance(tgt, str):
                return normalize_vote_target(tgt, alive_names, name)
        except Exception:
            pass
        return None

    async def _run_vote_phase(self) -> Optional[str]:
        await self._set_phase(VOTE)
        await self.log_system("公议已毕，开始投票放逐。", phase=VOTE)

        for round_idx in range(2):
            alive = [p for p in self.players if p["alive"]]
            alive_names = [p["name"] for p in alive]
            if len(alive) <= 1:
                return None

            votes: List[str] = []
            for p in alive:
                await self.wait_if_paused()
                tgt = await self._get_vote_from_player(p, alive_names)
                if tgt:
                    votes.append(tgt)

            if not votes:
                await self.log_system("无人有效投票，本日无人被放逐。")
                return None

            winner, is_tie = tally_votes(votes)
            if not is_tie and winner is not None:
                return winner
            if round_idx == 0:
                await self.log_system("平票，加投一轮。")
                continue
            await self.log_system("两轮仍平票，本日无人被放逐。")
            return None
        return None

    def _init_agents(self):
        for p in self.players:
            sys_prompt = get_role_prompt(
                p["name"],
                p["personality"],
                p["role"],
                p.get("tags"),
            )
            agent = DialogAgent(name=p["name"], sys_prompt=sys_prompt, model_client=self.model_client)
            self.agents[p["name"]] = agent

    async def emit(self, event_type: str, data: dict):
        """触发事件推送到前端"""
        if self.emit_callback:
            await self.emit_callback(event_type, data)

    async def broadcast(
        self,
        msg: Msg,
        is_thought: bool = False,
        audience: Optional[List[str]] = None,
    ):
        """广播消息并同步到 Web 端；`audience` 仅 THOUGHT 有效时：仅名单内真人客户端展示（预言家查验）。"""
        event_type = "THOUGHT" if is_thought else "SPEECH"
        payload: Dict = {
            "sender": msg.name,
            "content": msg.content,
            "role": msg.role,
        }
        if audience:
            payload["audience"] = audience
        await self.emit(event_type, payload)

        if not is_thought:
            for p in self.players:
                if p["alive"]:
                    self.agents[p["name"]].observe(msg)

    async def _emit_state(self) -> None:
        await self.emit(
            "STATE_UPDATE",
            {
                "day": self.day,
                "phase": self._phase,
                "players": self.players,
                "lastNightSummary": self._last_night_summary,
            },
        )

    async def log_system(
        self,
        content: str,
        *,
        phase: Optional[str] = None,
        last_night_summary: Optional[str] = None,
    ) -> None:
        await self.emit("SYSTEM", content)
        if phase is not None:
            self._phase = phase
        if last_night_summary is not None:
            self._last_night_summary = last_night_summary
        await self._emit_state()

    async def _set_phase(self, phase: str) -> None:
        self._phase = phase
        await self._emit_state()

    def _build_dawn_summary(self) -> str:
        if not self._last_night_death_names:
            return "昨夜平安夜。"
        return f"昨夜离场：{'、'.join(self._last_night_death_names)}。"

    def _parse_json(self, text: str) -> dict:
        text = text.strip()
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]
        return json.loads(text.strip())

    async def _await_step_if_needed(self) -> None:
        if not self._step_mode or not self.is_running:
            return
        await self.emit("GAME_CONTROL", {"stepWaiting": True})
        loop = asyncio.get_event_loop()
        self._step_future = loop.create_future()
        try:
            await asyncio.wait_for(self._step_future, timeout=86400.0)
        except asyncio.TimeoutError:
            pass
        finally:
            self._step_future = None
            await self.emit("GAME_CONTROL", {"stepWaiting": False})

    async def _terminate_for_budget(self) -> None:
        if not self.is_running:
            return
        self.is_running = False
        await self.log_system(
            "本局因模型调用次数已达上限而结束（原因：budget）。可重新开始一局。",
            phase=GAME_OVER,
        )

    def _stopped_reply(self, agent: DialogAgent) -> Msg:
        return Msg(name=agent.name, content="（对局已结束。）", role="assistant")

    async def _safe_reply(self, agent: DialogAgent, msg: Msg) -> Msg:
        """A-2/A-3：步进与预算在每次模型调用前生效。"""
        await self.wait_if_paused()
        if not self.is_running:
            return self._stopped_reply(agent)
        await self._await_step_if_needed()
        if not self.is_running:
            return self._stopped_reply(agent)
        if self._max_llm_calls > 0 and self._llm_calls_used >= self._max_llm_calls:
            await self._terminate_for_budget()
            return self._stopped_reply(agent)
        self._llm_calls_used += 1
        return await asyncio.to_thread(agent.reply, msg)

    async def _last_words_after_exile(self, eliminated_name: str) -> None:
        """B-7：放逐后遗言，再接猎人开枪等。"""
        await self._set_phase(LAST_WORDS)
        await self.log_system(f"请听【{eliminated_name}】最后一言。", phase=LAST_WORDS)
        agent = self.agents.get(eliminated_name)
        if not agent:
            return
        if self.human_player_name == eliminated_name:
            content = await self._wait_player_reply_phase(
                eliminated_name,
                LAST_WORDS,
                "你已出局，请留下最后一言（全场可见）。",
                timeout=120.0,
                timeout_notice=f"{eliminated_name} 遗言超时，以省略带过。",
            )
            await self.broadcast(Msg(name=eliminated_name, content=content, role="assistant"))
        else:
            resp = await self._safe_reply(
                agent,
                Msg(name="系统", content="你已出局，请留最后一言（全场可见）。", role="user"),
            )
            await self.broadcast(resp)

    async def night_phase(self) -> None:
        """附录三顺序：狼 → 女巫 → 预言家 → 统一结算（B-3～B-5）；猎人夜间中刀可开枪（B-6）。"""
        await self.wait_if_paused()
        await self.log_system(
            f"--- 第 {self.day} 天：夜幕降临，权谋流转 ---",
            phase=NIGHT_WOLF,
        )

        wolf_target = await self._night_wolf_actions()
        self.killed_tonight = wolf_target

        witch_used_antidote = False
        poison_target: Optional[str] = None
        witches = [p for p in self.players if p["role"] == "女巫" and p["alive"]]
        if witches:
            await self.wait_if_paused()
            await self._set_phase(NIGHT_WITCH)
            witch_used_antidote, poison_target = await self._night_witch_actions(wolf_target, witches[0])

        seers = [p for p in self.players if p["role"] == "预言家" and p["alive"]]
        if seers:
            await self.wait_if_paused()
            await self._set_phase(NIGHT_SEER)
            await self._night_seer_actions(seers[0])

        self.poisoned_tonight = poison_target
        await self._resolve_night_deaths(wolf_target, witch_used_antidote, poison_target)

    async def _night_wolf_actions(self) -> Optional[str]:
        werewolves = [p for p in self.players if p["role"] == "狼人" and p["alive"]]
        if not werewolves:
            return None

        alive = get_alive_player_names(self.players)
        raw: List[Optional[str]] = []

        for w in werewolves:
            await self.wait_if_paused()
            wolf_agent = self.agents[w["name"]]
            prompt = (
                f"今晚打算除掉谁？存活者：{', '.join(alive)}。"
                '请以 JSON 输出：{"target":"姓名","reason":"..."}，target 须为存活者之一。'
            )
            resp = await self._safe_reply(wolf_agent, Msg(name="系统", content=prompt, role="user"))
            t: Optional[str] = None
            try:
                data = self._parse_json(resp.content)
                cand = data.get("target")
                if cand is not None and str(cand).strip() not in ("", "None"):
                    cn = str(cand).strip()
                    if cn in alive:
                        t = cn
                r = data.get("reason")
                if r is None or (isinstance(r, str) and not r.strip()) or str(r).strip() == "None":
                    reason_str = "……"
                else:
                    reason_str = str(r).strip()
                await self.broadcast(
                    Msg(name=wolf_agent.name, content=f"[暗处思考] {reason_str}", role="assistant"),
                    is_thought=True,
                )
            except Exception:
                pass
            raw.append(t)

        consensus = wolf_consensus_target(raw[:2] if len(raw) >= 2 else raw)
        if len(werewolves) >= 2 and consensus is None and any(x is not None for x in raw[:2]):
            await self.log_system("两狼目标不一致，视为空刀。")
        return consensus

    async def _night_witch_actions(
        self, wolf_target: Optional[str], witch: Dict
    ) -> Tuple[bool, Optional[str]]:
        wn = witch["name"]
        if not self.witch_antidote_available and not self.witch_poison_available:
            return False, None

        agent = self.agents[wn]
        knife = wolf_target or "无（空刀）"
        prompt = (
            f"你是女巫。今晚狼人刀口为：{knife}。"
            f"解药剩余：{'1' if self.witch_antidote_available else '0'}，毒药剩余：{'1' if self.witch_poison_available else '0'}。"
            "同夜不可既用解药又用毒药。输出 JSON："
            '{"use_antidote":true/false,"poison_target":"姓名或null"}'
        )
        resp = await self._safe_reply(agent, Msg(name="系统", content=prompt, role="user"))
        try:
            data = self._parse_json(resp.content)
        except Exception:
            return False, None

        alive_names = get_alive_player_names(self.players)
        use_ant = bool(data.get("use_antidote"))
        pr = data.get("poison_target")
        pt: Optional[str] = None
        if pr is not None and str(pr).strip() not in ("", "None"):
            pt = str(pr).strip()

        used_antidote = False
        if use_ant and self.witch_antidote_available and wolf_target:
            if wolf_target in alive_names:
                self.witch_antidote_available = False
                used_antidote = True

        if used_antidote and pt:
            pt = None

        poison_victim: Optional[str] = None
        if (
            pt
            and self.witch_poison_available
            and pt in alive_names
            and pt != wn
            and not used_antidote
        ):
            self.witch_poison_available = False
            poison_victim = pt

        return used_antidote, poison_victim

    async def _night_seer_actions(self, seer: Dict) -> None:
        sn = seer["name"]
        alive = [p["name"] for p in self.players if p["alive"] and p["name"] != sn]
        if not alive:
            return
        agent = self.agents[sn]
        prompt = (
            f"你是预言家。今晚要查验哪位存活者？可选：{', '.join(alive)}。"
            '只输出 JSON：{"target":"姓名"}'
        )
        resp = await self._safe_reply(agent, Msg(name="系统", content=prompt, role="user"))
        try:
            data = self._parse_json(resp.content)
            tgt = data.get("target")
            if tgt is None:
                return
            tn = str(tgt).strip()
            if tn not in alive:
                return
        except Exception:
            return

        pl = find_player_by_name(self.players, tn)
        if not pl:
            return
        camp = "狼人" if pl["role"] == "狼人" else "好人"
        content = f"【{tn}】的阵营是：{camp}。"
        await self.broadcast(
            Msg(name=sn, content=content, role="assistant"),
            is_thought=True,
            audience=[sn],
        )

    async def _resolve_night_deaths(
        self,
        wolf_target: Optional[str],
        witch_used_antidote: bool,
        poison_target: Optional[str],
    ) -> None:
        to_kill: Dict[str, str] = {}

        if wolf_target and not witch_used_antidote:
            pl = find_player_by_name(self.players, wolf_target)
            if pl and pl["alive"]:
                to_kill[wolf_target] = "wolf"

        if poison_target:
            pl = find_player_by_name(self.players, poison_target)
            if pl and pl["alive"]:
                to_kill[poison_target] = "poison"

        for name in list(to_kill.keys()):
            pl = find_player_by_name(self.players, name)
            if pl:
                pl["alive"] = False

        self._last_night_death_names = sorted(to_kill.keys())

        for name, cause in list(to_kill.items()):
            if cause != "wolf":
                continue
            pl = find_player_by_name(self.players, name)
            if pl and pl.get("role") == "猎人":
                await self._hunter_shoot_if_applicable(name)

    async def _wait_human_hunter_shoot(
        self, hunter_name: str, alive: List[str], intro_zh: str
    ) -> str:
        prompt = (
            f"{intro_zh}须指定一名存活者带走，或写「弃」不开枪。"
            f" 存活：{', '.join(alive)}"
        )
        return (
            await self._wait_player_reply_phase(
                hunter_name,
                HUNTER_SHOOT,
                prompt,
                timeout=300.0,
                timeout_notice=f"{hunter_name} 猎人开枪超时，视为放弃。",
                timeout_fallback="弃",
            )
        ).strip()

    async def _execute_hunter_shoot(
        self,
        hunter_name: str,
        *,
        intro_zh: str,
        record_in_night_summary: bool,
    ) -> None:
        """猎人带走一名存活者；真人用 WAITING_PLAYER.phase=hunter_shoot。"""
        alive = [p["name"] for p in self.players if p["alive"]]
        if not alive:
            return

        tn: Optional[str] = None
        if self.human_player_name == hunter_name:
            raw = await self._wait_human_hunter_shoot(hunter_name, alive, intro_zh)
            tn = normalize_vote_target(raw, alive, hunter_name)
        else:
            agent = self.agents.get(hunter_name)
            if not agent:
                return
            prompt = (
                f"你是猎人，{intro_zh}存活者：{', '.join(alive)}。"
                '只输出 JSON：{"target":"姓名"} 或 {"abstain":true} 放弃开枪。'
            )
            resp = await self._safe_reply(agent, Msg(name="系统", content=prompt, role="user"))
            try:
                data = self._parse_json(resp.content)
                if data.get("abstain"):
                    return
                tgt = data.get("target")
                if tgt is None:
                    return
                tn = normalize_vote_target(str(tgt).strip(), alive, hunter_name)
            except Exception:
                return

        if not tn:
            return
        pl = find_player_by_name(self.players, tn)
        if pl and pl["alive"]:
            pl["alive"] = False
            await self.log_system(f"【猎人】临终一箭，带走了【{tn}】。")
            if record_in_night_summary and tn not in self._last_night_death_names:
                self._last_night_death_names.append(tn)

    async def _hunter_shoot_if_applicable(self, hunter_name: str) -> None:
        """猎人夜间死于狼刀时可开枪；毒杀不会进入此分支。"""
        await self._execute_hunter_shoot(
            hunter_name,
            intro_zh="你已中刀将逝，须射杀一名存活者。",
            record_in_night_summary=True,
        )

    async def _hunter_shoot_after_vote_exile(self, hunter_name: str) -> Optional[str]:
        """白昼放逐的猎人可开枪（附录六 6.3）；返回胜负若有。"""
        await self._set_phase(HUNTER_SHOOT)
        await self._execute_hunter_shoot(
            hunter_name,
            intro_zh="你已被白昼投票放逐，可开一箭带走一名存活者。",
            record_in_night_summary=False,
        )
        return check_winning(self.players)

    async def day_phase(self) -> Optional[str]:
        await self.wait_if_paused()
        dawn_summary = self._build_dawn_summary()
        await self.log_system(
            f"--- 第 {self.day} 天：曙光初现 ---",
            phase=DAWN,
            last_night_summary=dawn_summary,
        )
        await self._set_phase(DISCUSSION)

        # 讨论环节
        for p in self.players:
            if p["alive"]:
                await self.wait_if_paused()
                if self.human_player_name and p["name"] == self.human_player_name:
                    user_msg = await self._wait_human_speech(
                        p["name"],
                        "轮到你在白昼公议中发言，请写下你的见解（全场可见）。",
                    )
                    await self.broadcast(user_msg)
                else:
                    agent = self.agents[p["name"]]
                    resp = await self._safe_reply(
                        agent,
                        Msg(name="系统", content="请发表你的见解。", role="user"),
                    )
                    await self.broadcast(resp)
                await self.wait_if_paused()
                await asyncio.sleep(1) # 模拟思考间隔，增加 Web 端观看体验

        eliminated = await self._run_vote_phase()
        if eliminated:
            pl = find_player_by_name(self.players, eliminated)
            if pl:
                is_hunter = pl.get("role") == "猎人"
                pl["alive"] = False
                await self.log_system(
                    f"众人指认【{eliminated}】，将其逐出城外。",
                    phase=VOTE,
                )
                await self._last_words_after_exile(eliminated)
                if not self.is_running:
                    return None
                w_mid = check_winning(self.players)
                if w_mid:
                    return w_mid
                if is_hunter:
                    winner = await self._hunter_shoot_after_vote_exile(eliminated)
                    if winner:
                        return winner

        return check_winning(self.players)

    async def run_game(self):
        self.is_running = True
        self.paused = False
        await self.log_system(
            "三国狼人杀：权谋与忠诚，正式开启！",
            phase=DAWN,
        )
        if self._human_rejected:
            await self.log_system(
                "提示：所填「自扮演之名」不在本局八人名册内，已按观战推演（全 NPC）。",
            )
        if self.human_player_name:
            await self.log_system(
                f"你已扮演【{self.human_player_name}】：轮到该角色发言或投票时，须由你亲自输入。",
            )
        if self._stub_mode:
            await self.log_system(
                "【演习模式】当前未配置真实模型密钥，对话由本地占位逻辑生成，不消耗线上 API 配额。",
            )
        if self._max_llm_calls > 0:
            await self.log_system(
                f"本局已启用模型调用上限：最多 {self._max_llm_calls} 次，用尽后自动终局（budget）。",
            )
        if self._step_mode:
            await self.log_system(
                "已开启「一步再演」：每次即将调用模型前会等待你点侧栏「下一步模型」。",
            )
        while self.is_running:
            self.killed_tonight = None
            await self.wait_if_paused()
            await self.night_phase()
            if not self.is_running:
                break
            await self.wait_if_paused()
            winner = check_winning(self.players)
            if winner:
                await self.log_system(
                    f"天下大势已定！{winner} 阵营获得了胜利！",
                    phase=GAME_OVER,
                )
                self.is_running = False
                break
            winner = await self.day_phase()
            if not self.is_running:
                break
            if winner:
                await self.log_system(
                    f"天下大势已定！{winner} 阵营获得了胜利！",
                    phase=GAME_OVER,
                )
                self.is_running = False
                break
            self.day += 1
