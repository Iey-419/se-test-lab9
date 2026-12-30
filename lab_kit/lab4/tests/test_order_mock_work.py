"""实验 4 · Mock 版单测（工作副本；自带 tests/test_order_mock.py 不动）

与 Stub 版的分工：
- Stub 版自己写假类，关注"我让依赖返回什么、业务结果是什么"；
- Mock 版用 unittest.mock 记录交互，关注"该调的调了没有、次数与参数对不对"。

这里被测对象 OrderService 始终是真的，只 Mock 两个外部依赖。

运行（在 lab_kit/lab4 下）：
    ..\\..\\venv\\Scripts\\python.exe -m pytest -q tests/test_order_mock_work.py
"""
from unittest.mock import Mock

import pytest

from app.order.service import OrderError, OrderService


def _service(inventory_ok=True):
    inv = Mock()
    inv.reserve.return_value = inventory_ok
    notify = Mock()
    return OrderService(inv, notify), inv, notify


def test_reserve_called_once_with_exact_arguments():
    """R3：库存只预占 1 次，并且 sku/qty 必须原样传下去。"""
    svc, inv, _ = _service()

    svc.place_order("u9", "SKU-2", 3, 5.5)

    inv.reserve.assert_called_once_with("SKU-2", 3)


def test_notify_called_once_with_user_id_and_formatted_amount():
    """R4：通知恰好 1 次，user_id 正确，文案含两位小数的总额。"""
    svc, _, notify = _service()

    svc.place_order("u9", "SKU-2", 3, 5.5)

    notify.send.assert_called_once()
    args, kwargs = notify.send.call_args
    assert kwargs == {}
    assert args[0] == "u9"
    assert "16.50" in args[1]


def test_qty_zero_has_no_interaction_at_all():
    """R1：qty<=0 时连依赖都不应该被调用（交互断言抓"多调了"的缺陷）。"""
    svc, inv, notify = _service()

    with pytest.raises(OrderError, match="qty must be positive"):
        svc.place_order("u1", "SKU-1", 0, 10.0)

    inv.reserve.assert_not_called()
    notify.send.assert_not_called()


def test_out_of_stock_does_not_send_notification():
    """R2：预占失败后不能发通知；交互断言抓"返回值对、通知却发了"的缺陷。"""
    svc, inv, notify = _service(inventory_ok=False)

    with pytest.raises(OrderError, match="out of stock"):
        svc.place_order("u1", "SKU-1", 1, 10.0)

    inv.reserve.assert_called_once_with("SKU-1", 1)
    notify.send.assert_not_called()


def test_notify_timeout_still_returns_created():
    """R5：通知抛 ConnectionError 时订单仍成立；send 确实被尝试了 1 次。"""
    svc, _, notify = _service()
    notify.send.side_effect = ConnectionError("sms gateway timeout")

    result = svc.place_order("u1", "SKU-1", 1, 10.0)

    assert result["status"] == "created"
    assert result["notified"] is False
    assert result["total"] == 10.0
    notify.send.assert_called_once()
    args, _ = notify.send.call_args
    assert args[0] == "u1"
    assert "10.00" in args[1]


def test_corrected_version_of_overmocked_example():
    """对应骨架里的反面例子：被测对象必须是真的，只 Mock 外部依赖。"""
    svc, inv, notify = _service()

    result = svc.place_order("u1", "S", 1, 1.0)

    assert result["status"] == "created"
    assert result["notified"] is True
    inv.reserve.assert_called_once_with("S", 1)
    notify.send.assert_called_once()
