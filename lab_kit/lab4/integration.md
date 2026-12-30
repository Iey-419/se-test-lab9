# 三种集成策略对比（lab4）

- 被测：`app/integration_demo/modules.py`（A → B → C 三层，含 1 处缺陷，**只读不改**）
- 探针：`integration_probe.py`（只调用、不改被测代码）
- 输入：`sku="S"`、`qty_text="0"`；正常对照为 `qty_text="1"`
- 命令（在 `lab_kit/lab4` 下）：`..\..\venv\Scripts\python.exe runlog.py integration_probe.py`
- 原始输出见 `run.log` 中 `integration_probe.py` 那一段

## 1. 三层职责

```text
ModuleA.submit(sku, qty_text)
    -> ModuleB.build_line(sku, qty_text)
        -> ModuleC.parse_qty(qty_text)
```

| 层 | 职责 | 本节关心的点 |
|---|---|---|
| A | 入口，把 B 的结果包成 `{"line": ...}` | 只转发，不校验数量 |
| B | 业务装配，校验数量并生成 `"SKU x N"` | 有 `qty <= 0` 的兜底校验 |
| C | 解析数量文本为整数 | 对 `"0"` 返回 `0`；对负数/非法文本返回 `None` |

`SPEC.md` 只定义了 `OrderService` 的 R1–R7，**没有给 `integration_demo` 写规格**。
代码里 `ModuleC.parse_qty("0")` 返回 `0`（不是 `None`），而 `ModuleB.build_line`
又写了一遍 `if qty <= 0: raise ValueError("qty must be > 0")`。
因此"0 应该在 C 层被判非法，还是在 B 层被判非法"没有唯一答案——这正是第 4 节要说的契约归属问题。

## 2. 三策略实跑原始输出

> 以下为 `run.log` 中 `integration_probe.py` 段的原始行（第 78–105 行）。

```text
自顶向下: ModuleA(b=StubB()).submit('S', '0') -> {'line': 'stub'}

自底向上: ModuleC().parse_qty('0') -> 0
自底向上: ModuleB().build_line('S', '0') -> ValueError: qty must be > 0
自底向上: ModuleA().submit('S', '0') -> ValueError: qty must be > 0

一次集成: ModuleA().submit('S', '0') -> ValueError: qty must be > 0

正常对照（qty_text='1'）:
ModuleC().parse_qty('1') -> 1
ModuleB().build_line('S', '1') -> 'S x 1'
ModuleA().submit('S', '1') -> {'line': 'S x 1'}
```

## 3. 三策略对比表

> 结果列必须来自上面的实跑输出；不要照抄手册示例里的"自底向上最早在 C 层"。

| 策略 | 需要的桩数 | 该缺陷最早暴露的层级 | 暴露时能否定位到 C | 适用条件 |
|---|---|---|---|---|
| 自顶向下 | 1（StubB） | **未暴露**（StubB 把 B/C 挡掉，A 只拿到 `'stub'`） | 否 | 高层逻辑先稳定、接口未定，可先用桩确认入口契约 |
| 自底向上 | 0 | **B 层**（单独测 C 只返回 0、不报错；真实 C 接入 B 时 B 抛出 `ValueError: qty must be > 0`） | 能（刚接入的就是 C，回溯一层即可） | 底层模块先成熟、接口稳定 |
| 一次集成 | 0 | **B 层**（异常从 B 抛出、经 A 传到顶层） | 需回溯（顶层只看到 `ValueError`） | 系统小、想尽快看到整体 |

填表提示（不是结果）：
- 自顶向下这行只跑了 `ModuleA(b=StubB()).submit("S", "0")`，B/C 有没有被真正执行，看输出就知道。
- 自底向上的 C 行只打印了返回值，没有任何断言——**打印 0 不等于测试失败**。
- 一次集成在 A 层看到的只是从 B 传上来的异常；要回答"能不能定位到 C"，看异常信息里有没有 C 的痕迹。

## 4. 契约归属：比"哪个策略更早"更值得说的问题

三策略的差异，表面上是"哪个策略最先报错"，实质是**你在哪一层放了能发现差异的断言**：

1. `ModuleC.parse_qty` 的契约没有规格化。`"0"` 该返回 `0` 还是 `None`，
   决定了"0 非法"这条规则的归属。现在 C 返回 `0`、B 又兜底校验，规则被写了两遍，归属不清。
2. 因此单独测 C 时，只要断言不是"该返回 None"，就不会失败；
   C 层究竟有没有缺陷，取决于你拿什么当契约。把"缺陷最早暴露在 C 层"当成自然结论，
   等于把"我以为的契约"当成了规格。
3. 自底向上把真实 C 接到 B 上时，B 的 `qty <= 0` 校验才会让这个差异变成可观察的异常；
   这时离 C 只隔一层，容易回溯到 `parse_qty`。一次集成同样在 B 抛出，
   但 A 只看到 `ValueError`，必须回到 B 才能定位。
4. 改法（二选一，并把契约写进规格/注释，且只保留一处校验）：
   - **方案 A**：`parse_qty` 只接受正整数，`<=0` 返回 `None`；B 只保留 `qty is None -> "bad qty"`。
   - **方案 B**：`parse_qty` 只做解析（`0` 合法返回 `0`），"数量必须 > 0"归 B，
     并在 B 的规格里写清；删掉/明确 C 不做业务校验。

## 5. 为什么"一次集成"看起来最快，却对定位最不友好

一次集成看似最快见到异常，但它把 A/B/C 同时接进来，顶层 A 只看到 B 抛出的同一个
`ValueError: qty must be > 0`，异常信息里没有任何 C 的痕迹。要判断"0 是 C 解析出来的 0，
还是 B 又校验了一遍"，只能顺着 A→B→C 的调用链回读代码。自底向上则不同：它是刚把真实 C
接到 B 上就出现异常，此时手里只有 B 和刚接入的 C 两个模块，回溯一层就能定位到
`parse_qty`。所以"一次集成最快"只省了组装时间，代价是定位时要多走一遍调用链。

## 6. 本项目更适合哪种策略（结论）

本项目更适合**自底向上**。理由：

1. 系统只有三层，C 是纯函数，按 C→B→A 的次序接入，每一步只增加一个真实模块，出了问题范围立刻缩到最后接入的那一对模块。
2. 实跑数据支持：单独测 C 时 `parse_qty("0")` 只返回 `0`、不报错；把真实 C 接入 B 后，B 才抛出 `ValueError: qty must be > 0`。异常出现的现场只有 B 和 C，回溯一层就能定位到 `parse_qty` 的返回值。
3. 自顶向下用 StubB 会把 B/C 整段挡掉（A 只拿到 `'stub'`），缺陷要等到很晚才露头；一次集成虽快，但顶层 A 只看到 B 抛出的同一个异常，要回读 B/C 才能判断是 C 的返回值问题，定位成本更高。

前提：先把第 4 节说的 `parse_qty` 契约写清；否则"最早暴露层级"只是断言位置的倒影，而不是代码自然暴露的层级。

## 7. 同步进报告

把第 2 节输出、第 3 节表、第 6 节结论同步到 `report.md` 的 3.4 节；
契约归属分析同步到 `report.md` 的 1 节与 3.6 节。
