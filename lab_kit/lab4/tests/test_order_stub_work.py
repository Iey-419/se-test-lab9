"""实验 4 · Stub 版单测（工作副本；自带 tests/test_order_stub.py 不动）

目的：用两个手写替身（Stub）把 InventoryClient / NotifyClient 隔离掉，
让 OrderService 的逻辑能独立、稳定、可重复地测。

分工：
- Stub 只实现被测代码会调用的那一个方法，返回可控的值；
- 它同时记录"被调用了什么"，用来核对 R1/R2/R4 的副作用要求。
- 断言以 SPEC.md 的 R1–R7 为依据，不照抄实现。

运行（在 lab_kit/lab4 下）：
    ..\\..\\venv\\Scripts\\python.exe -m pytest -q tests/test_order_stub_work.py
"""
import pytest

from app.order.service import OrderError, OrderService


class StubInventory:
    """库存替身：实现 reserve，用 ok 控制预占结果，用 calls 记录参数。"""

    def __init__(self, ok=True):
        self.ok = ok
        self.calls = []

    def reserve(self, sku, qty):
        self.calls.append((sku, qty))
        return self.ok


class StubNotify:
    """通知替身：实现 send，用 fail 控制是否抛 ConnectionError。

    calls 记录所有尝试（包括失败那次）；sent 只记录成功发送的。
    """

    def __init__(self, fail=False):
        self.fail = fail
        self.calls = []
        self.sent = []

    def send(self, user_id, text):
        self.calls.append((user_id, text))
        if self.fail:
            raise ConnectionError("sms gateway timeout")
        self.sent.append((user_id, text))
        return True


def make_service(inventory_ok=True, notify_fail=False):
    inv = StubInventory(inventory_ok)
    notify = StubNotify(notify_fail)
    return OrderService(inv, notify), inv, notify


# ---------------- 正常路径 ----------------

def test_normal_order_returns_three_fields():
    """R3 + R6：成功订单只返回 status/notified/total 三个键，status 固定 created。"""
    svc, inv, notify = make_service()

    result = svc.place_order("u1", "SKU-1", 2, 10.0)

    assert result == {"status": "created", "notified": True, "total": 20.0}
    assert set(result) == {"status", "notified", "total"}


def test_inventory_receives_exact_sku_and_qty():
    """R3：预占用的是调用方给的 sku 与 qty，不能传错。"""
    svc, inv, _ = make_service()

    svc.place_order("u1", "SKU-1", 2, 10.0)

    assert inv.calls == [("SKU-1", 2)]


def test_success_notifies_once_with_user_id_and_amount():
    """R4：通知恰好 1 次，参数是 user_id 与含总额的文案。"""
    svc, _, notify = make_service()

    svc.place_order("u1", "SKU-1", 2, 10.0)

    assert len(notify.sent) == 1
    user_id, text = notify.sent[0]
    assert user_id == "u1"
    assert "20.00" in text


def test_decimal_amount_shows_two_decimal_places():
    """R3：3 × 5.5 = 16.5，通知文案里必须是 16.50（%.2f）。"""
    svc, _, notify = make_service()

    result = svc.place_order("u9", "SKU-2", 3, 5.5)

    assert result["total"] == 16.5
    assert "16.50" in notify.sent[0][1]


# ---------------- 失败路径 ----------------

def test_out_of_stock_raises_and_does_not_notify():
    """R2：库存不足抛 OrderError("out of stock")，且不能发通知。"""
    svc, inv, notify = make_service(inventory_ok=False)

    with pytest.raises(OrderError, match="out of stock"):
        svc.place_order("u1", "SKU-1", 1, 10.0)

    assert inv.calls == [("SKU-1", 1)]
    assert notify.calls == []


def test_qty_zero_raises_without_touching_dependencies():
    """R1：qty <= 0 直接抛错，库存与通知一次都不能调用。"""
    svc, inv, notify = make_service()

    with pytest.raises(OrderError, match="qty must be positive"):
        svc.place_order("u1", "SKU-1", 0, 10.0)

    assert inv.calls == []
    assert notify.calls == []


def test_negative_qty_raises_without_touching_dependencies():
    """R1：负数同样属于 qty <= 0。"""
    svc, inv, notify = make_service()

    with pytest.raises(OrderError, match="qty must be positive"):
        svc.place_order("u1", "SKU-1", -1, 10.0)

    assert inv.calls == []
    assert notify.calls == []


def test_notify_failure_still_creates_order():
    """R5：通知抛 ConnectionError 时订单仍成立，notified=False。"""
    svc, inv, notify = make_service(notify_fail=True)

    result = svc.place_order("u1", "SKU-1", 1, 10.0)

    assert result == {"status": "created", "notified": False, "total": 10.0}
    assert inv.calls == [("SKU-1", 1)]
    assert len(notify.calls) == 1
    assert notify.sent == []
