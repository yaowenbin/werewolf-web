import asyncio
import json
import os
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from .services.engine import AsyncThreeKingdomsWerewolf
from .core_internal.model_client import create_game_model_client, is_stub_model_client
from .api.characters import load_roster_rows, router as char_router
from .services.board_config import DEFAULT_BOARD_KEY, get_role_pool
from .services.start_validation import validate_roster_for_start

game_model_client = create_game_model_client()

app = FastAPI(title="Werewolf Web API")

app.include_router(char_router, prefix="/api/characters", tags=["characters"])


@app.get("/api/health")
async def health():
    """供前端在连 WebSocket 前探测后端是否存活（走 Vite /api 代理）。"""
    return {"ok": True}


@app.get("/api/game/board")
async def game_board():
    """单机版当前默认板子（B-0），供前端规则摘要等。"""
    pool = get_role_pool(DEFAULT_BOARD_KEY)
    return {
        "boardKey": DEFAULT_BOARD_KEY,
        "playerCount": len(pool),
        "roles": pool,
    }


@app.get("/api/game/model-mode")
async def game_model_mode():
    """A-4：演习 Stub / 实盘，供顶栏角标。"""
    return {
        "mode": "stub" if is_stub_model_client(game_model_client) else "live",
    }


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.websocket("/ws/game")
async def game_endpoint(websocket: WebSocket):
    await websocket.accept()

    async def send_to_client(event_type: str, data: Any):
        await websocket.send_json({"type": event_type, "data": data})

    # 连接阶段不创建引擎：避免初始化异常导致浏览器侧表现为「WebSocket 握手失败」
    engine: AsyncThreeKingdomsWerewolf | None = None

    try:
        while True:
            raw_data = await websocket.receive_text()
            msg = json.loads(raw_data)

            if msg.get("type") == "START":
                human = (
                    msg.get("humanPlayerName")
                    or msg.get("human_player_name")
                    or ""
                )
                human = str(human).strip() or None
                role_pool = get_role_pool(DEFAULT_BOARD_KEY)
                rows = load_roster_rows()
                ok, err = validate_roster_for_start(rows, human, role_pool)
                if not ok:
                    await send_to_client("SYSTEM", err)
                    continue
                try:
                    step_mode = bool(
                        msg.get("stepMode") or msg.get("step_mode")
                    )
                    raw_max = msg.get("maxLlmCalls", msg.get("max_llm_calls"))
                    if raw_max is not None and str(raw_max).strip() != "":
                        try:
                            max_llm = max(0, int(raw_max))
                        except (TypeError, ValueError):
                            max_llm = 0
                    else:
                        max_llm = max(
                            0, int(os.getenv("GAME_MAX_LLM_CALLS", "0") or "0")
                        )
                    engine = AsyncThreeKingdomsWerewolf(
                        game_model_client,
                        emit_callback=send_to_client,
                        human_player_name=human,
                        roster_rows=rows,
                        role_pool=role_pool,
                        step_mode=step_mode,
                        max_llm_calls=max_llm,
                        stub_mode=is_stub_model_client(game_model_client),
                    )
                except Exception as e:
                    await send_to_client(
                        "SYSTEM",
                        f"开局失败（引擎初始化异常）: {e!s}，请检查后端日志与武将数据。",
                    )
                    continue
                asyncio.create_task(engine.run_game())
            elif msg.get("type") == "PAUSE":
                if engine and engine.is_running:
                    engine.set_paused(True)
                    await send_to_client(
                        "SYSTEM",
                        "对局已暂停：进行中的模型请求仍会结束；之后将在下一检查点等待，不再发起新请求（省 Token）。",
                    )
                    await send_to_client("GAME_CONTROL", {"paused": True})
            elif msg.get("type") == "RESUME":
                if engine:
                    engine.set_paused(False)
                    await send_to_client("GAME_CONTROL", {"paused": False})
                    await send_to_client("SYSTEM", "对局继续。")
            elif msg.get("type") == "PLAYER_REPLY":
                if engine:
                    engine.resolve_human_reply(msg.get("content", ""))
            elif msg.get("type") == "STEP_NEXT":
                if engine:
                    engine.resolve_step_next()
            elif msg.get("type") == "SURRENDER":
                if engine and engine.is_running:
                    asyncio.create_task(engine.end_surrender())
    except WebSocketDisconnect:
        print("Client disconnected")
