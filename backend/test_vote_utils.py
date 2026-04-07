import os
import sys

_BACKEND_ROOT = os.path.dirname(os.path.abspath(__file__))
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

from app.services.utils import normalize_vote_target, tally_votes


def test_tally_votes_clear_winner():
    assert tally_votes(["a", "a", "b"]) == ("a", False)


def test_tally_votes_tie():
    assert tally_votes(["a", "b"]) == (None, True)


def test_tally_votes_empty():
    assert tally_votes([]) == (None, False)


def test_normalize_vote():
    assert normalize_vote_target("张三", ["张三", "李四"], "王五") == "张三"
    assert normalize_vote_target("王五", ["张三", "李四"], "王五") is None
    assert normalize_vote_target("弃", ["张三"], "李四") is None
