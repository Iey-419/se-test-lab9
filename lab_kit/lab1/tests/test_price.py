"""实验 1：请把下面的半成品补到 >= 8 条有效断言（每条断言都必须可能失败）

判定有效的三条标准：
1) 断言基于 SPEC.md，不是基于代码实现；
2) 断言能因为某处缺陷而失败（写 assert True / 只判类型都不算）；
3) 断言包含预期值，不是只判"不抛异常"。
"""
import pytest
from app.price import apply_discount, calc_tax, final_price

class TestApplyDiscount:
    def test_regular(self):
        # 100 元打10%折 => 90.00
        assert apply_discount(100, 0.10) == pytest.approx(90.00)

    def test_boundary_rate_zero(self):
        # 折扣0，返回原价
        assert apply_discount(200, 0.0) == pytest.approx(200.00)

    def test_boundary_rate_max(self):
        # 折扣上限0.30合法
        assert apply_discount(100, 0.30) == pytest.approx(70.00)

    def test_invalid_rate_over_max(self):
        # rate=0.31抛出ValueError
        with pytest.raises(ValueError):
            apply_discount(100, 0.31)

    def test_invalid_amount_negative(self):
        # 负金额抛异常
        with pytest.raises(ValueError):
            apply_discount(-10, 0.1)

    def test_rounding_half_up(self):
        # 四舍五入ROUND_HALF_UP，例如 amount=100.015 rate=0
        assert apply_discount(100.015, 0.0) == pytest.approx(100.02)

class TestCalcTax:
    def test_general(self):
        # general税率0.13；100元计税13.00
        assert calc_tax(100, "general") == pytest.approx(13.00)

    def test_agri(self):
        assert calc_tax(100, "agri") == pytest.approx(9.00)

    def test_service(self):
        assert calc_tax(100, "service") == pytest.approx(6.00)

    def test_unknown_category(self):
        # 未知分类抛出ValueError，信息含unknown category
        with pytest.raises(ValueError, match="unknown category"):
            calc_tax(100, "luxury")

class TestFinalPrice:
    def test_member_minus_five(self):
        # 正常会员减5；原价100 rate0 category general
        # 折后100，税13 →113，会员减5 →108.00
        assert final_price(100, 0, "general", is_member=True) == pytest.approx(108.00)

    def test_member_not_below_zero(self):
        # 会员减5后不能负数：折后+税=3元，减5 →0.00
        assert final_price(2, 0, "service", is_member=True) == pytest.approx(0.00)

    def test_tax_is_on_discounted_price(self):
        # 税是对【折后价】计税，不是原价
        # amount=200 rate=0.1 →折后180；general税0.13 →税23.4；合计203.40
        assert final_price(200, 0.1, "general", is_member=False) == pytest.approx(203.40)
    
    # def test_invalid_amount_negative_calc_tax(self):
    #     with pytest.raises(ValueError):
    #         calc_tax(-0.01, "general")

    # def test_invalid_rate_negative(self):
    #     with pytest.raises(ValueError):
    #         apply_discount(100, -0.01)

    # def test_zero_amount(self):
    #     assert apply_discount(0, 0.1) == pytest.approx(0.0)