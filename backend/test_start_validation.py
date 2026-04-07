import os
import sys

_BACKEND_ROOT = os.path.dirname(os.path.abspath(__file__))
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

from app.services.board_config import DEFAULT_BOARD_KEY, get_role_pool, board_player_count
from app.services.start_validation import validate_roster_for_start


def test_board_config_standard_8():
    pool = get_role_pool(DEFAULT_BOARD_KEY)
    assert len(pool) == 8
    assert pool.count("狼人") == 2
    assert board_player_count() == 8


def test_validate_roster_ok():
    pool = get_role_pool(DEFAULT_BOARD_KEY)
    rows = [{"name": f"P{i}", "personality": "x", "tags": ["群雄"]} for i in range(8)]
    ok, err = validate_roster_for_start(rows, None, pool)
    assert ok and err == ""


def test_validate_roster_wrong_count():
    pool = get_role_pool(DEFAULT_BOARD_KEY)
    rows = [{"name": "A", "personality": "x", "tags": ["群雄"]}]
    ok, err = validate_roster_for_start(rows, None, pool)
    assert not ok
    assert "7" in err or "8" in err


def test_validate_roster_duplicate_name():
    pool = get_role_pool(DEFAULT_BOARD_KEY)
    base = {"personality": "x", "tags": ["群雄"]}
    rows = [{**base, "name": f"N{i}"} for i in range(7)]
    rows.append({**base, "name": "N0"})
    ok, err = validate_roster_for_start(rows, None, pool)
    assert not ok
    assert "重复" in err


def test_validate_human_not_in_roster():
    pool = get_role_pool(DEFAULT_BOARD_KEY)
    rows = [{"name": f"P{i}", "personality": "x", "tags": ["群雄"]} for i in range(8)]
    ok, err = validate_roster_for_start(rows, "不存在", pool)
    assert not ok
    assert "真人" in err or "名册" in err
