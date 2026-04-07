import os
import sys
from fastapi.testclient import TestClient
import pytest

# 保证从仓库根目录执行 pytest 时仍能导入 backend.app
_BACKEND_ROOT = os.path.dirname(os.path.abspath(__file__))
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

from app.main import app
from app.services.utils import check_winning

client = TestClient(app)

def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json().get("ok") is True


def test_tag_presets():
    r = client.get("/api/characters/meta/tag-presets")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    assert "谋士" in r.json()


def test_read_characters():
    # 测试群英名册接口
    response = client.get("/api/characters/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    if response.json():
        assert "tags" in response.json()[0]


def test_game_board():
    r = client.get("/api/game/board")
    assert r.status_code == 200
    j = r.json()
    assert j.get("boardKey") == "standard_8"
    assert j.get("playerCount") == 8
    assert isinstance(j.get("roles"), list)
    assert len(j["roles"]) == 8


def test_game_model_mode():
    r = client.get("/api/game/model-mode")
    assert r.status_code == 200
    assert r.json().get("mode") in ("stub", "live")


def test_add_character_validation():
    r = client.post(
        "/api/characters/",
        json={
            "name": "",
            "personality": "合法性格描述用于测试",
            "tags": ["群雄"],
        },
    )
    assert r.status_code == 422
    r2 = client.post(
        "/api/characters/",
        json={
            "name": "测试名号过长" * 20,
            "personality": "性格",
            "tags": ["群雄"],
        },
    )
    assert r2.status_code == 422

def test_game_logic_integration():
    # 验证核心逻辑迁移后是否正常
    players = [
        {"name": "狼王", "role": "狼人", "alive": True},
        {"name": "村民", "role": "村民", "alive": False}
    ]
    # 1对0，应该狼人胜利
    assert check_winning(players) == "狼人"

def test_websocket_connect():
    # 测试 WebSocket 握手
    with client.websocket_connect("/ws/game") as websocket:
        assert True # 握手成功
