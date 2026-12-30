"""实验 4 · 三策略实跑探针（只读 app/integration_demo，不改被测代码）

用法（在 lab_kit\\lab4 目录下）：
    ..\\..\\venv\\Scripts\\python.exe runlog.py integration_probe.py

它把三种策略依次跑一遍并打印原始结果，输出直接进 run.log。
输入固定为 sku="S"、qty_text="0"（正常对照用 qty_text="1"）。

注意：
- 单独测 C 时只会得到返回值 0，**不会报错**——没有断言就没有"失败"；
- 自顶向下用 StubB 时，B/C 根本不执行，缺陷不会暴露；
- 自底向上把真实 C 接到 B 上时，B 才会抛出 ValueError；
- 一次集成同样在 B 抛出，但顶层 A 只看到 ValueError，需要回溯。
"""
import sys

from app.integration_demo.modules import ModuleA, ModuleB, ModuleC

# Windows 控制台默认可能是 cp936；脚本独立运行时也保证中文能打印。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


class StubB:
    """自顶向下用的 B 桩：只固定返回一个字符串，不执行真实 B/C。"""

    def build_line(self, sku, qty_text):
        return "stub"


def show(label, fn):
    """执行 fn，打印结果或异常，不修改任何被测对象。"""
    try:
        print("%s -> %r" % (label, fn()))
    except Exception as exc:  # noqa: BLE001 - 探针要记录所有异常现象
        print("%s -> %s: %s" % (label, type(exc).__name__, exc))


def main():
    print("三层职责: A.submit -> B.build_line -> C.parse_qty")
    print("缺陷候选: C.parse_qty('0') 返回 0（B 期望解析层把 0 判非法时返回 None）")
    print()

    print("== 0. 先看 C 对几种输入的返回值（只观察，不做断言） ==")
    for text in ("0", "1", "-1", "abc"):
        show("ModuleC().parse_qty(%r)" % text, lambda t=text: ModuleC().parse_qty(t))
    print()

    print("== 1. 自顶向下：先测 A，用 StubB 替换 B（1 个桩） ==")
    show("ModuleA(b=StubB()).submit('S', '0')", lambda: ModuleA(b=StubB()).submit("S", "0"))
    print()

    print("== 2. 自底向上：先测 C，再用真实 C 测 B，最后测 A（0 个桩） ==")
    show("ModuleC().parse_qty('0')", lambda: ModuleC().parse_qty("0"))
    show("ModuleB().build_line('S', '0')", lambda: ModuleB().build_line("S", "0"))
    show("ModuleA().submit('S', '0')", lambda: ModuleA().submit("S", "0"))
    print()

    print("== 3. 一次集成（大爆炸）：三个模块一起跑（0 个桩） ==")
    show("ModuleA().submit('S', '0')", lambda: ModuleA().submit("S", "0"))
    print()

    print("== 4. 正常输入对照（qty_text='1'，确认问题不是整个系统都坏） ==")
    show("ModuleA(b=StubB()).submit('S', '1')", lambda: ModuleA(b=StubB()).submit("S", "1"))
    show("ModuleC().parse_qty('1')", lambda: ModuleC().parse_qty("1"))
    show("ModuleB().build_line('S', '1')", lambda: ModuleB().build_line("S", "1"))
    show("ModuleA().submit('S', '1')", lambda: ModuleA().submit("S", "1"))


if __name__ == "__main__":
    main()
