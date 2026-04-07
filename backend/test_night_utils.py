"""夜间工具与共识逻辑单测（附录六 6.1）。"""
import os
import sys

_BACKEND_ROOT = os.path.dirname(os.path.abspath(__file__))
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

from app.services.utils import wolf_consensus_target


def test_wolf_consensus_single():
    assert wolf_consensus_target(["刘备"]) == "刘备"
    assert wolf_consensus_target([None]) is None


def test_wolf_consensus_two_agree():
    assert wolf_consensus_target(["关羽", "关羽"]) == "关羽"


def test_wolf_consensus_two_mismatch():
    assert wolf_consensus_target(["关羽", "张飞"]) is None
    assert wolf_consensus_target(["关羽", None]) is None
