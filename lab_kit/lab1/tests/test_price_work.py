"""实验 1：有效断言（工作副本）

来源：前 13 条按自带骨架 tests/test_price.py 的方法名重写（原文件保持不动）；
第 14–17 条为补齐覆盖率缺口与自己补的边界用例。
每条断言都对应 SPEC.md 的一条规则，不依据实现细节。

运行（在 lab_kit/lab1 目录下）：
  ..\\..\\venv\\Scripts\\python.exe runlog.py -m pytest tests\\test_price_work.py -q --cov=app --cov-branch --cov-report=term-missing
"""
import pytest

from app.price import apply_discount, calc_tax, final_price


class TestApplyDiscount:
    def test_regular(self):
        # SPEC §1：100 元、rate=0.10 → 90.00
        assert apply_discount(100, 0.10) == pytest.approx(90.00)

    def test_boundary_rate_zero(self):
        # SPEC §1：rate=0 合法，返回原价
        assert apply_discount(200, 0.0) == pytest.approx(200.00)

    def test_boundary_rate_max(self):
        # SPEC §1：rate=0.30 是合法端点
        assert apply_discount(100, 0.30) == pytest.approx(70.00)

    def test_invalid_rate_over_max(self):
        # SPEC §1：rate>0.30 抛 ValueError（端点 +0.01）
        with pytest.raises(ValueError):
            apply_discount(100, 0.31)

    def test_invalid_rate_negative(self):
        # SPEC §1：rate<0 抛 ValueError（端点 −0.01）
        with pytest.raises(ValueError):
            apply_discount(100, -0.01)

    def test_invalid_amount_negative(self):
        # SPEC §1：amount<0 抛 ValueError
        with pytest.raises(ValueError):
            apply_discount(-10, 0.1)

    def test_zero_amount(self):
        # SPEC §1 边界示例：0 元 → 0.0
        assert apply_discount(0, 0.1) == pytest.approx(0.0)

    def test_rounding_half_up(self):
        # SPEC §1：ROUND_HALF_UP，100.015 → 100.02（不是银行家舍入的 100.02/100.01 随便写）
        assert apply_discount(100.015, 0.0) == pytest.approx(100.02)


class TestCalcTax:
    def test_general(self):
        # SPEC §2：general 0.13
        assert calc_tax(100, "general") == pytest.approx(13.00)

    def test_agri(self):
        # SPEC §2：agri 0.09
        assert calc_tax(100, "agri") == pytest.approx(9.00)

    def test_service(self):
        # SPEC §2：service 0.06
        assert calc_tax(100, "service") == pytest.approx(6.00)

    def test_unknown_category(self):
        # SPEC §2：未知品类抛 ValueError，信息含 "unknown category"
        with pytest.raises(ValueError, match="unknown category"):
            calc_tax(100, "luxury")

    def test_category_is_case_sensitive(self):
        # SPEC §4：不校验大小写，"General" 属于未知品类
        with pytest.raises(ValueError, match="unknown category"):
            calc_tax(100, "General")

    def test_invalid_amount_negative(self):
        # SPEC §2：amount<0 抛 ValueError（这条补的是 app/price.py:32 的缺口）
        with pytest.raises(ValueError):
            calc_tax(-0.01, "general")


class TestFinalPrice:
    def test_member_minus_five(self):
        # SPEC §3：折后 100 + 税 13 − 5 = 108.00
        assert final_price(100, 0, "general", is_member=True) == pytest.approx(108.00)

    def test_member_not_below_zero(self):
        # SPEC §3：减到负数按 0；2 + 0.12 = 2.12 − 5 < 0 → 0.00
        assert final_price(2, 0, "service", is_member=True) == pytest.approx(0.00)

    def test_tax_is_on_discounted_price(self):
        # SPEC §3：税按折后价 180 计（23.40），合计 203.40；若税按原价计会得 206.00
        assert final_price(200, 0.1, "general") == pytest.approx(203.40)


# ─────────────────────────────────────────────────────────────────────────────
# M3（先税后折）存活后要补的用例：**先保持注释**。
# 做 M3 那一次必须是"17 条用例"，M3 才会存活；记录完"存活"再取消注释，
# 重跑得 18 passed（原实现），再套 M3 得 1 failed（1.06 vs 1.05）→ 证明它杀死了 M3。
# ─────────────────────────────────────────────────────────────────────────────
class TestM3Killer:
    def test_tax_rounding_uses_discounted_price(self):
        # 折后 1.03×0.9=0.927→0.93；税 0.93×0.13=0.1209→0.12；合计 1.05
        # 若先税后折：(1.03+0.13)×0.9=1.044→1.04
        assert final_price(1.03, 0.1, "general") == pytest.approx(1.05)
