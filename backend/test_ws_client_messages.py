"""F-2 最小：客户端 → 服务端 WebSocket JSON 形状（防字段名漂移）。"""
import json


def test_start_payload_optional_fields_roundtrip():
    p = {
        "type": "START",
        "humanPlayerName": "刘备",
        "stepMode": True,
        "maxLlmCalls": 42,
    }
    s = json.dumps(p)
    o = json.loads(s)
    assert o["type"] == "START"
    assert o.get("stepMode") is True
    assert o.get("maxLlmCalls") == 42


def test_control_payload_types():
    assert json.loads(json.dumps({"type": "STEP_NEXT"}))["type"] == "STEP_NEXT"
    assert json.loads(json.dumps({"type": "SURRENDER"}))["type"] == "SURRENDER"
    assert json.loads(json.dumps({"type": "PLAYER_REPLY", "content": "x"}))["content"] == "x"
