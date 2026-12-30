"""实验 5：接口测试（规格先行）

唯一规格来源：lab_kit/lab5/openapi.json；字段清单见 lab_kit/lab5/facts.md。
约束（A3）：只读取 facts.md 中登记的字段；事实表没有的字段不写进请求体，也不写进断言。
每条用例前由 autouse fixture 调 POST /api/_reset 复位库存/订单，避免测试污染产生伪 409。
失败归因见 lab_kit/lab5/attribution.md。
"""
from decimal import Decimal, ROUND_HALF_UP

import pytest
import requests

BASE = "http://127.0.0.1:5050"
TIMEOUT = 5


@pytest.fixture(autouse=True)
def _reset_server_state():
    """每条用例前把服务端库存/订单复位。

    被测服务是模块级全局状态：下单会扣库存且重启才恢复。不复位的话，
    跑到后面的用例库存就光了，后面全是伪 409 —— 你会把它误判成"系统缺陷"。
    POST /api/_reset 只做测试前置，不作为业务接口断言。
    """
    try:
        r = requests.post(BASE + "/api/_reset", timeout=TIMEOUT)
    except requests.RequestException as e:  # 服务没起，让用例自己失败得更清楚
        pytest.fail("被测服务未启动或 5050 不可达：%s" % e)
    if r.status_code != 200:
        pytest.fail("POST /api/_reset 返回 %s，测试前置复位失败" % r.status_code)


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _assert_product(p):
    """F06-F10：Product 的 5 个必填字段及类型、status 枚举。"""
    for field in ("id", "name", "price", "stock", "status"):
        assert field in p, "Product 缺必填字段 %s" % field
    assert _is_int(p["id"]), "id 应为 integer，实际 %r" % (p["id"],)
    assert isinstance(p["name"], str), "name 应为 string，实际 %r" % (p["name"],)
    assert _is_number(p["price"]), "price 应为 number，实际 %r" % (p["price"],)
    assert _is_int(p["stock"]), "stock 应为 integer，实际 %r" % (p["stock"],)
    assert p["status"] in ("on", "off"), "status 只能 on/off，实际 %r" % (p["status"],)


def _assert_order(o):
    """F14-F18：Order 的 5 个必填字段及类型、state 固定 created。"""
    for field in ("order_id", "product_id", "quantity", "amount", "state"):
        assert field in o, "Order 缺必填字段 %s" % field
    assert _is_int(o["order_id"]), "order_id 应为 integer，实际 %r" % (o["order_id"],)
    assert _is_int(o["product_id"]), "product_id 应为 integer，实际 %r" % (o["product_id"],)
    assert _is_int(o["quantity"]), "quantity 应为 integer，实际 %r" % (o["quantity"],)
    assert _is_number(o["amount"]), "amount 应为 number，实际 %r" % (o["amount"],)
    assert o["state"] == "created", "state 只能 created，实际 %r" % (o["state"],)


def _expected_amount(price, quantity):
    """F17：amount = 单价 × 数量，ROUND_HALF_UP 保留 2 位小数。"""
    return (Decimal(str(price)) * quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _get_price(pid):
    """测试数据：从被测接口读取单价；价格是运行时数据，不写死在断言里。"""
    r = requests.get(BASE + "/api/products/%s" % pid, timeout=TIMEOUT)
    assert r.status_code == 200
    return r.json()["price"]


def _post_order(product_id, quantity):
    return requests.post(
        BASE + "/api/orders",
        json={"product_id": product_id, "quantity": quantity},
        timeout=TIMEOUT,
    )


def test_list_products_ok():
    # 依据 F02 / F03 / F06-F10
    r = requests.get(BASE + "/api/products", timeout=TIMEOUT)
    assert r.status_code == 200
    body = r.json()
    assert _is_int(body["total"]), "total 应为 integer，实际 %r" % (body["total"],)
    assert isinstance(body["items"], list), "items 应为 array"
    assert body["total"] == len(body["items"]), "total 应等于 items 长度"
    for product in body["items"]:
        _assert_product(product)


def test_list_products_filter_on():
    # 依据 F01 / F10
    r = requests.get(BASE + "/api/products", params={"status": "on"}, timeout=TIMEOUT)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == len(body["items"])
    assert all(p["status"] == "on" for p in body["items"]), "status=on 时 items 只能包含 on 商品"


def test_list_products_filter_off():
    # 依据 F01 / F10
    r = requests.get(BASE + "/api/products", params={"status": "off"}, timeout=TIMEOUT)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == len(body["items"])
    assert all(p["status"] == "off" for p in body["items"]), "status=off 时 items 只能包含 off 商品"


def test_list_products_invalid_status():
    # 依据 F01 / F04：非法 status 必须 400 + E_PARAM，不是空列表
    r = requests.get(BASE + "/api/products", params={"status": "pending"}, timeout=TIMEOUT)
    assert r.status_code == 400
    assert r.json()["code"] == "E_PARAM"


def test_product_detail_ok():
    # 依据 F05 / F06-F10
    r = requests.get(BASE + "/api/products/1", timeout=TIMEOUT)
    assert r.status_code == 200
    product = r.json()
    _assert_product(product)
    assert product["id"] == 1, "响应 id 应等于路径 pid"


def test_product_detail_404():
    # 依据 F05 / F11 / F25
    r = requests.get(BASE + "/api/products/999", timeout=TIMEOUT)
    assert r.status_code == 404
    body = r.json()
    assert body["code"] == "E_NOT_FOUND"
    assert isinstance(body["message"], str), "404 的 Error.message 应为 string"


def test_create_order_happy_path():
    # 依据 F12-F18 / F22-F23
    price = _get_price(1)
    r = _post_order(1, 2)
    assert r.status_code == 200
    order = r.json()
    _assert_order(order)
    assert order["product_id"] == 1
    assert order["quantity"] == 2
    assert Decimal(str(order["amount"])) == _expected_amount(price, 2)

    # F22 / F23：order_id 可用 GET /api/orders/{oid} 回查，且 Order 字段一致
    detail = requests.get(BASE + "/api/orders/%s" % order["order_id"], timeout=TIMEOUT)
    assert detail.status_code == 200
    fetched = detail.json()
    _assert_order(fetched)
    for field in ("order_id", "product_id", "quantity", "amount", "state"):
        assert fetched[field] == order[field], "回查字段 %s 与创建响应不一致" % field


def test_create_order_quantity_min():
    # 依据 F13 / F16 / F17：quantity 下界 1 合法
    price = _get_price(1)
    r = _post_order(1, 1)
    assert r.status_code == 200
    order = r.json()
    _assert_order(order)
    assert order["quantity"] == 1
    assert Decimal(str(order["amount"])) == _expected_amount(price, 1)


def test_create_order_quantity_max():
    # 依据 F13 / F16 / F17：quantity 上界 99 合法
    price = _get_price(4)
    r = _post_order(4, 99)
    assert r.status_code == 200
    order = r.json()
    _assert_order(order)
    assert order["quantity"] == 99
    assert Decimal(str(order["amount"])) == _expected_amount(price, 99)


def test_create_order_quantity_zero():
    # 依据 F13 / F19：quantity=0 越界
    r = _post_order(1, 0)
    assert r.status_code == 400
    assert r.json()["code"] == "E_PARAM"


def test_create_order_quantity_100():
    # 依据 F13 / F19：quantity=100 越界
    r = _post_order(1, 100)
    assert r.status_code == 400
    assert r.json()["code"] == "E_PARAM"


def test_create_order_quantity_not_integer():
    # 依据 F13 / F19：quantity 类型必须 integer
    r = _post_order(1, "1")
    assert r.status_code == 400
    assert r.json()["code"] == "E_PARAM"


def test_create_order_missing_quantity():
    # 依据 F13 / F19：quantity 必填
    r = requests.post(BASE + "/api/orders", json={"product_id": 1}, timeout=TIMEOUT)
    assert r.status_code == 400
    assert r.json()["code"] == "E_PARAM"


def test_create_order_missing_product_id():
    # 依据 F12 / F19：product_id 必填
    r = requests.post(BASE + "/api/orders", json={"quantity": 1}, timeout=TIMEOUT)
    assert r.status_code == 400
    assert r.json()["code"] == "E_PARAM"


def test_create_order_product_id_not_integer():
    # 依据 F12 / F19：product_id 类型必须 integer
    r = _post_order("1", 1)
    assert r.status_code == 400
    assert r.json()["code"] == "E_PARAM"


def test_create_order_product_not_found():
    # 依据 F12 / F20：商品不存在
    r = _post_order(999, 1)
    assert r.status_code == 404
    assert r.json()["code"] == "E_NOT_FOUND"


def test_create_order_off_shelf():
    # 依据 F21：商品下架
    r = _post_order(3, 1)
    assert r.status_code == 409
    assert r.json()["code"] == "E_OFF_SHELF"


def test_create_order_no_stock():
    # 依据 F21：库存不足
    r = _post_order(2, 1)
    assert r.status_code == 409
    assert r.json()["code"] == "E_NO_STOCK"


def test_order_detail_404():
    # 依据 F22 / F24 / F25：订单不存在
    r = requests.get(BASE + "/api/orders/999", timeout=TIMEOUT)
    assert r.status_code == 404
    body = r.json()
    assert body["code"] == "E_NOT_FOUND"
    assert isinstance(body["message"], str), "404 的 Error.message 应为 string"


def test_create_order_amount_rounds_half_up():
    # 依据 F17 / F08：单价 0.125 × 1 = 0.125，ROUND_HALF_UP 保留 2 位应为 0.13
    price = _get_price(4)
    r = _post_order(4, 1)
    assert r.status_code == 200
    order = r.json()
    _assert_order(order)
    expected = _expected_amount(price, 1)
    assert Decimal(str(order["amount"])) == expected, (
        "F17 规定 amount = 单价 × 数量，ROUND_HALF_UP 保留 2 位；"
        "单价 %s × 1 的规格值应为 %s，实际返回 %s" % (price, expected, order["amount"])
    )
