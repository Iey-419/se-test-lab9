"""实验三补充用例（不改自带的 tests/test_classify.py，保留它作为基线）。

目的：补上自带 9 条用例没有走到的 3 个可行判定分支：
  - score < 0：节点 2 -> 4；
  - is_retake 真且 level 不是 A：节点 10 -> 12（D6 假）；
  - 申诉时 level 已经是 A：节点 14 -> 16（D8 假）。

覆盖率盲区实验（report.md §3.6）用的 90 分重修断言先保持注释：
先让“score > 90”这个变异体在全绿测试下存活，再取消注释让测试变红。
"""
import pytest

from app.classify import classify_score


def test_negative_score_raises():
    """score < 0 为真：覆盖 2 -> 4（D1 真）。"""
    with pytest.raises(ValueError):
        classify_score(-1)


def test_retake_below_a():
    """is_retake 为真、level 不是 A：覆盖 10 -> 12（D6 假）。"""
    assert classify_score(80, is_retake=True) == "B"


def test_appeal_at_a():
    """申诉时 level 已是 A：覆盖 14 -> 16（D8 假）。"""
    assert classify_score(95, has_appeal=True) == "A"


# 覆盖率盲区验证：先保持注释。
# 做完“把第 26 行改成 if is_retake and score > 90:”的变异实验并确认原测试仍全绿后，
# 再取消注释，确认变异体会被这条断言杀死；随后恢复 app/classify.py。
def test_retake_boundary_90():
    assert classify_score(90, is_retake=True) == "B"
