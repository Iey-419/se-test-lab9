import pytest
from price import apply_discount, calc_tax, final_price

# 验证规格 1：正常计算 amount * (1 - rate) 并保留 2 位小数
def test_apply_discount_normal():
    assert apply_discount(100, 0.15) == pytest.approx(85.0)

# 验证规格 1 边界示例：0 元 → 0.0
def test_apply_discount_zero_amount():
    assert apply_discount(0, 0.15) == pytest.approx(0.0)

# 验证规格 1 边界：rate=0.30 合法（含端点）
def test_apply_discount_max_rate():
    assert apply_discount(100, 0.30) == pytest.approx(70.0)

# 验证规格 1 边界：rate=0 合法（含端点）
def test_apply_discount_min_rate():
    assert apply_discount(100, 0) == pytest.approx(100.0)

# 验证规格 1：返回保留 2 位小数，且使用 ROUND_HALF_UP
def test_apply_discount_round_half_up():
    assert apply_discount(10.05, 0.1) == pytest.approx(9.05)

# 验证规格 1：amount 负数 → ValueError
def test_apply_discount_negative_amount():
    with pytest.raises(ValueError):
        apply_discount(-0.01, 0.1)

# 验证规格 1：rate 小于 0 → ValueError
def test_apply_discount_negative_rate():
    with pytest.raises(ValueError):
        apply_discount(100, -0.01)

# 验证规格 1 边界示例：rate=0.31 抛错
def test_apply_discount_max_rate_exceeded():
    with pytest.raises(ValueError):
        apply_discount(100, 0.31)

# 验证规格 2：general 税率 0.13
def test_calc_tax_general():
    assert calc_tax(100, "general") == pytest.approx(13.0)

# 验证规格 2：agri 税率 0.09
def test_calc_tax_agri():
    assert calc_tax(100, "agri") == pytest.approx(9.0)

# 验证规格 2：service 税率 0.06
def test_calc_tax_service():
    assert calc_tax(100, "service") == pytest.approx(6.0)

# 验证规格 2：amount 为 0 时返回 0.0
def test_calc_tax_zero_amount():
    assert calc_tax(0, "service") == pytest.approx(0.0)

# 验证规格 2：保留 2 位小数且使用 ROUND_HALF_UP
def test_calc_tax_round_half_up():
    assert calc_tax(0.5, "general") == pytest.approx(0.07)

# 验证规格 2：amount 负数 → ValueError
def test_calc_tax_negative_amount():
    with pytest.raises(ValueError):
        calc_tax(-0.01, "general")

# 验证规格 2：category 不在表 → ValueError 且错误信息含 "unknown category"
def test_calc_tax_unknown_category():
    with pytest.raises(ValueError) as exc_info:
        calc_tax(100, "unknown_cat")
    assert "unknown category" in str(exc_info.value)

# 验证规格 4：不校验 category 大小写，"General" 属于未知品类，抛错
def test_calc_tax_uppercase_category():
    with pytest.raises(ValueError) as exc_info:
        calc_tax(100, "General")
    assert "unknown category" in str(exc_info.value)

# 验证规格 3：非会员正常计算，先 apply_discount 再对折后价计税相加
def test_final_price_normal():
    assert final_price(100, 0.1, "agri") == pytest.approx(98.1)

# 验证规格 3：is_member=True 时总额再减 5 元
def test_final_price_member():
    assert final_price(100, 0.1, "general", is_member=True) == pytest.approx(96.7)

# 验证规格 3：会员减到负数时按 0 计
def test_final_price_member_floor_zero():
    assert final_price(2, 0, "general", is_member=True) == pytest.approx(0.0)

# 验证规格 3：返回保留 2 位小数（含 ROUND_HALF_UP 进位）
def test_final_price_rounding():
    assert final_price(10.05, 0.1, "general") == pytest.approx(10.23)

# 验证规格 3 与 1 结合：传入非法 amount 抛错
def test_final_price_invalid_amount():
    with pytest.raises(ValueError):
        final_price(-0.01, 0, "general")

# 验证规格 3 与 1 结合：传入非法 rate 抛错
def test_final_price_invalid_rate():
    with pytest.raises(ValueError):
        final_price(100, 0.31, "general")

# 验证规格 3 与 2 结合：传入非法 category 抛错
def test_final_price_invalid_category():
    with pytest.raises(ValueError) as exc_info:
        final_price(100, 0, "unknown_cat")
    assert "unknown category" in str(exc_info.value)

