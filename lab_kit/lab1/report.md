# 实验 1：AI 辅助单元测试与断言 实验报告

| 项 | 内容 |
|---|---|
| 姓名 / 学号 | 钟籽妍 / 3224004386 |
| 班级 | 软件工程卓越工程师班 |
| 实验环境 | Windows 11 · Python 3.12.7 · pytest 9.0.3 |
| 实验用时 | 约 6 小时，分 4 次完成 |
| 提交日期 | 2026-12-10 |
| AI 使用 | 用了；DeepSeek 生成测试与审计提示词，23+5 条 AI 用例逐条按 `SPEC.md` 核对 |

## 1. 任务与我的理解

这次实验要给 `app/price.py` 的三个函数（`apply_discount` 折扣、`calc_tax` 计税、`final_price` 应付金额）写单元测试，
重点不是把覆盖率刷到 100%，而是让每条断言"有可能失败"，再用变异测试证明它真的抓得住错。
理解上的三个关键点：`rate` 是**折扣力度**（0.1 表示打 9 折，不是打 1 折）；税按**折后价**计，不是按原价；
会员减 5 元**不能减成负数**。另外"13 个空壳全绿"不是代码正确，只说明断言不存在。

**规格中我发现的模糊点 / 需求缺口**：

1. **输入金额超过 2 位小数时，先规范化再算，还是算完再舍入？** SPEC §1 只规定"返回四舍五入保留 2 位"，
   没说入参是否先取整到分。以 `apply_discount(100.015, 0.1)` 为例：先乘后舍得 90.01，先舍后乘得 90.02，差 1 分钱。
2. **中间结果是否逐级舍入？** SPEC §3 只说"先折扣、再对折后价计税、相加"，但没说 `apply_discount` 的结果
   先舍入到分再参与计税，还是整体算完只舍入一次。实现里是**逐级**舍入（`net` 已是 2 位小数），
   所以在极端输入上会与"一次性舍入"差 1 分。测试按实现的实际口径断言，并在此说明该口径未经规格确认。

> 说明：SPEC §1 已写清舍入方式与 `rate` 上限，这些**不算**缺口；上面两条是 SPEC 未规定的精度口径。

## 2. 环境与准备

```text
$ python -V
Python 3.12.7

$ pip list | grep -Ei "pytest|coverage|requests|flask|playwright 
coverage           7.17.5
Flask              3.1.3
pytest             9.0.3
pytest-cov         7.1.0
requests           2.34.2
```

- 起步时遇到的第一个问题及解决：`run.log` 一开始用 PowerShell 的 `>` 重定向生成，被写成 UTF-16LE，
  用编辑器打开是"二进制"，读不出内容；改用 `runlog.py` 以 UTF-8 追加写入后正常。
- 自检结果：`python lab_kit/check_env.py` → 汇总: PASS 11 / FAIL 0 / SKIP 2

## 3. 过程与数据

### 3.1 基线（动手之前）

> 说明：自带骨架的 13 个空壳第一次运行同样是 `13 passed`——这就是"假绿"，全绿只证明函数被调用、不证明行为正确。
> 但骨架文件在早期作业里已被就地填写（见第 5 节），空壳版无法再重现，因此基线取"填好的 13 条断言"这一版，
> 它正好能暴露覆盖率缺口。

```text
$ python -m pytest tests/test_price.py -q --cov=app --cov-branch --cov-report=term-missing
13 passed
Name           Stmts   Miss Branch BrPart  Cover   Missing
app\price.py      32      1     14      1    96%   32
TOTAL             32      1     14      1    96%
```

我这时的判断：13 条全绿，但语句覆盖只有 **96%（31/32）**、分支覆盖 **96%（13/14，1 个分支只走了一半）**，
说明"全绿"不等于测到；没覆盖到的正是 `calc_tax` 的负数分支（`app/price.py:32` 的 `raise`）。

### 3.2 我做了什么（按步骤）

| 步骤 | 我改/加了什么 | 为什么这么改 | 结果（数字） |
|---|---|---|---|
| 1 | 把 13 个空壳按方法名重写进 `tests/test_price_work.py` | 每条断言对应 SPEC 一条规则，且都可能失败 | 13 passed |
| 2 | 10 处 `==` 改成 `pytest.approx(...)` | 浮点精确相等会在实现细节变化时误报失败，且误报与真缺陷无法区分 | 13 passed |
| 3 | 补 4 条缺口用例：`rate=-0.01`、`calc_tax(-0.01)`、`amount=0`、`"General"` 大小写 | 补上 `calc_tax` 负数分支（原缺 1 条语句）与 `r<0`、0 元、大小写三个边界 | 17 passed，覆盖率 100% |
| 4 | 做 3 个变异（M1 边界 / M2 阈值 / M3 顺序） | 验证断言能否抓住实现被改错 | 见 3.4：M1、M2 杀死，M3 存活 |
| 5 | 记录 M3 存活，补 `final_price(1.03, 0.1, "general")` | 用二次舍入的差别区分"先折后税"与"先税后折" | 18 passed；套 M3 后 1 failed，M3 变红 |

### 3.3 关键数据表

| 指标 | 基线 | 终稿 | 说明 |
|---|---|---|---|
| 语句覆盖 | 96%（31/32） | **100%（32/32）** | 之前缺 `app/price.py:32`（`calc_tax` 的负数 `raise`） |
| 分支覆盖 | 96%（13/14，1 个部分命中） | **100%（14/14）** | 缺的是 `calc_tax` 里 `if a < 0` 的"真"分支 |
| 用例数 | 13 | 18 | 13 条来自骨架 + 4 条自补 + 1 条 M3 杀手 |

> 分支覆盖用 `--cov-branch` 才有：`... -m pytest tests\test_price_work.py --cov=app --cov-branch --cov-report=term-missing`。

### 3.4 变异测试

| 变异 | 改动 | 结果（N passed / M failed） | 杀死了吗 | 说明 |
|---|---|---|---|---|
| M1 边界 | `apply_discount` 第 23 行 `if r < 0 or r > MAX_DISCOUNT:` → `if r <= 0 or r > MAX_DISCOUNT:` | **13 passed / 4 failed** | 杀死 | `rate=0` 从合法变成抛错：`test_boundary_rate_zero`、`test_rounding_half_up`、`test_member_minus_five`、`test_member_not_below_zero` 全红 |
| M2 阈值 | 第 5 行 `"general": Decimal("0.13")` → `Decimal("0.1301")` | **14 passed / 3 failed** | 杀死 | `test_general`（13.01≠13.0）、`test_member_minus_five`（108.01≠108.0）、`test_tax_is_on_discounted_price`（203.42≠203.40） |
| M3 顺序 | `final_price` 改成真"先税后折"：`tax = calc_tax(_d(amount), category)`、`total = (_d(amount) + _d(tax)) * (Decimal(1) - _d(rate))` | 17 passed / 0 failed | **存活** | 数学上 `a×(1−r)×(1+t) = (a + a×t)×(1−r)`，只有**两次舍入**的边界才分得开 |

复原证明：每次变异后 `copy price.py.bak app\price.py`，
`certutil -hashfile app\price.py SHA256` = 【6fefc755db46d9e5e21b312398465826ba615d2f7bb64a57fd16f8cead6985d5】，`git status` 中 `app/` 无改动。

M3 存活后补的断言（`tests/test_price_work.py` 末尾，取消注释后启用）：

```python
class TestM3Killer:
    def test_tax_rounding_uses_discounted_price(self):
        # 折后 1.03×0.9=0.927→0.93；税 0.93×0.13=0.1209→0.12；合计 1.05
        # 若先税后折：(1.03+0.13)×0.9=1.044→1.04
        assert final_price(1.03, 0.1, "general") == pytest.approx(1.05)
```

- 原实现 + 18 条：**18 passed**
- 套 M3 + 18 条：**17 passed / 1 failed**（`TestM3Killer`，实际 1.04 ≠ 1.05）→ 这条断言杀死了 M3。

### 3.5 AI 审计发现

| 编号 | 用例/说法（摘要） | 判定 | 理由 | 规格依据 |
|---|---|---|---|---|
| A-01 | 第 2 轮第 5 条：`apply_discount(100, 0.1 + 0.2)` **必须**抛 `ValueError`，理由是"浮点结果为 0.30000000000000004，严格大于 0.30" | 剔除 | 规格说的是十进制取值 0~0.30；`0.1+0.2` 的十进制值就是 0.30，属**合法端点**。这条断言验收的是二进制表示，换一种实现（如 `Decimal("0.1")+Decimal("0.2")`）就立刻变红，属于 AI 编造的"浮点超限必须抛错"规则 | SPEC §1（rate 0~0.30，含端点） |
| A-02 | 第 1 轮 `test_calc_tax_zero_amount`，注释写"验证规格 2：amount 为 0 时返回 0.0" | 修改（改标注） | SPEC §2 只规定 `amount<0` 抛错与三个税率，没有"0 元返回 0.0"这一条；那句示例在 §1。断言本身成立（0×0.06=0），但依据挂错了条款 | SPEC §1 边界示例；SPEC §2 |
| A-03 | 整份 AI 文件写成 `from price import apply_discount, calc_tax, final_price` | 修改 | 实际模块是 `app.price`，按原样跑会 `ModuleNotFoundError`，23 条一条都执行不了（覆盖率 0） | 项目结构 `lab1/app/price.py` |
| A-04 | 第 2 轮第 2 条与第 1 轮 `test_final_price_rounding` 输入输出完全相同（`10.05, 0.1, general → 10.23`） | 合并 | 重复用例只增加运行时间，不增加覆盖；它想抓的"一次性舍入"缺陷已由 δ 与第 1 轮那条共同覆盖 | — |
| A-05 | 自审补充（非 AI）：骨架原 13 条全用 `==` 比浮点 | 修改 | `Decimal` 结果转 `float` 后与字面量不保证同一二进制表示，实现稍变就误报；误报与真缺陷无法区分 | 手册任务 3 注意第 1 条；SPEC §1「保留 2 位小数」 |

> 审计结论：AI 的**数值计算**几乎全对（23 条里数值期望只错 A-02 的标注），
> 问题集中在"把实现细节当成规格"（A-01、A-02）和"跑不起来的工程细节"（A-03）。
> 这也说明第 1 轮提示词里"只依据规格"的约束是有效的——它没编造优惠券、库存这类完全不存在的行为。

### 3.6 覆盖率局限（100% 仍漏 bug 的例子）

M3 把计税挪到折扣之前，**17 条用例、语句 100%、分支 100%，依然全绿**。
原因不是覆盖不到，而是数学等价：`a×(1−r)×(1+t)` 与 `(a+a×t)×(1−r)` 在实数上相等，
差别只在两次 `quantize` 的舍入上。直到补了 `final_price(1.03, 0.1, "general")`
（正确 1.05，变异后 1.04）才变红。
结论：**覆盖率衡量"代码有没有被执行"，断言密度才决定"错误会不会被拦住"**。

### 3.7 图表 / 截图

- 覆盖率报告截图：`coverage.png`（可选，没有不扣分）
- `pytest` / `coverage` 的原始结尾行已写进 3.1、3.3、3.4，`run.log` 里有完整上下文

## 4. 结论与判断

覆盖率 100% 不等于断言到位：M3 把"先折后税"改成"先税后折"，17 条用例、语句与分支都 100% 仍然全绿；
直到补上 1.03 元那条二次舍入用例才变红（1.04 ≠ 1.05）。
这说明覆盖率只能证明代码被执行过，能不能拦住错误取决于断言有没有卡在**数值边界**上。

## 5. 问题、卡点与归因

| 问题 | 我一开始以为 | 真正原因 | 怎么确认的 |
|---|---|---|---|
| `run.log` 打开是二进制、读不出来 | 以为 pytest 坏了 | PowerShell `>` 把输出写成 UTF-16LE | 文件里能看到大量 `00` 字节；换成 `runlog.py` 写 UTF-8 后正常 |
| 断言失败信息里的中文变成 `��` | 以为编辑器编码坏了 | `runlog.py` 按 UTF-8 解码子进程输出，但 pytest 在 Windows 上按 cp936 往管道写中文 | 只在中文字符处坏、ASCII 完好；给子进程设 `PYTHONIOENCODING=utf-8` 后正常 |
| `ERROR: file or directory not found: tests/test_price_work.py` | 以为路径写错 | 副本还没建就跑命令 | `dir tests` 确认文件不存在；复制骨架后正常 |
| 自带 `tests/test_price.py` 被就地改过 | 以为只能直接改原文件 | 任务包自带文件应保持原样，改动放在副本里 | 改为在 `tests/test_price_work.py` 上工作，3.1 已说明 |
| 第 5 步"取消注释后仍然 F" | 以为 M3 杀手写错了 | 上一轮 M2 的税率 `0.1301` 没复原，且 M3 也还没复原，两处改动叠加 | `grep 0.1301 app/price.py` 命中 → 从 `price.py.bak` 整份复制回来，18 条恢复全绿 |

## 6. AI 使用记录

| 轮次 | 我的提示词（原样） | AI 原始输出（关键部分） | 我改了什么、为什么 | 我怎么核对的 |
|---|---|---|---|---|
| 1 | "你是资深 Python 测试工程师。下面是价格计算模块的规格和源码。请只依据【规格】生成 pytest 测试，不要依据源码实现细节。要求：1) 覆盖正常值、边界值（含端点与 ±1）、非法输入；2) 每条断言必须可能失败，禁止 assert True / 只判类型；3) 浮点比较用 pytest.approx；4) 输出完整可运行的 tests/test_ai.py，并在每个测试上方用一行注释说明它验证了规格第几条。\n【规格】（SPEC.md 全文）\n【源码】（app/price.py 全文）" | 23 条用例，覆盖三个函数的正常值/端点/非法输入；全部用 `pytest.approx`；直接补上了 `calc_tax(-0.01)` 这个我原来漏的分支。开头写的是 `from price import ...` | 采纳 22 条思路、修改 import 为 `from app.price import ...`；把"0 元计税"那条的注释从"规格 2"改为"§1 示例延伸" | 逐条对 SPEC §1–§4；手工复算 9.05、98.1、96.7、10.23 四个值；`python -m pytest tests/test_ai.py` 确认能收集 |
| 2 | "再给 5 条更刁钻的边界用例，说明各自能抓什么缺陷；只依据下面的规格。"（故意没给 SPEC §4 的禁止项） | 5 条：1.125 的 HALF_UP、分步与一次性舍入差 1 分、2.05×0.13 的浮点精度、会员减到 0 的格式、以及"0.1+0.2 必须抛错" | 剔除第 5 条（编造浮点规则，见 A-01）、合并第 2 条（与第 1 轮重复，见 A-04）；前三条采纳进对照表 | 用 `Decimal` 手算 1.125→1.13、0.2665→0.27；`python round(1.125,2)` 验证 AI 说的银行家舍入确实是 1.12 |
| 3 | "覆盖率 100% 是否说明测试写好了？请给出反例。" | 结论"覆盖率是必要不充分条件"；给了 5 个反例：空壳测试、`assert is not None`、与实现同谋（按源码写 0.15）、精度盲区（只测 10.0 不测 1.125）、异常只判类型不判信息 | 采纳"同谋测试"和"精度盲区"两个观点写进 3.6 与第 4 节；没有采纳它"异常信息必须断言"的扩写（My spec 只对 unknown category 要求信息） | 用本实验的 M3 实测验证"100% 仍漏 bug"：17 条全绿但结果是错的 |

## 7. 自评（按 4 档 rubric：0/1/2/3 档 = 0/50/75/95 分）

| 评分要点 | 做到了吗 | 证据在哪 |
|---|---|---|
| ① 断言来自规格而非实现（折扣力度≠折后价、三档税率、先打折再计税） | 是 | "折扣力度≠折后价"：`test_regular`（100、rate=0.10 → 90.00）、`test_boundary_rate_max`（0.30 → 70.00）、`test_boundary_rate_zero`（rate=0 → 原价）；三档税率：`test_general`/`test_agri`/`test_service` 分别断言 13.00 / 9.00 / 6.00；先打折再计税：`test_tax_is_on_discounted_price`（200、0.1、general → 180+23.40=203.40，若按原价计税会得 206.00）。每条断言上方均注明 SPEC 条款，见 `tests/test_price_work.py` |
| ② 边界覆盖 0.125 四舍五入与负数拒收 | 是（同一判定点，未把 0.125 这个入参单独立条） | "分位恰好 .005、必须 HALF_UP 进位"的边界由 `test_rounding_half_up` 覆盖：`apply_discount(100.015, 0.0)` 期望 100.02，而 Python 内置 `round(100.015, 2)` 给 100.01，能区分两种舍入；AI 第 2 轮另核过 1.125→1.13、2.05×0.13=0.2665→0.27 两个同型边界（见 3.5 第 6 节）。负数拒收 4 条：`apply_discount` 的 `amount<0`、`calc_tax` 的 `amount<0`、`rate=-0.01`、`rate=0.31` |
| ③ 变异测试有具体数字（改了哪行、哪些测试仍通过、哪个输入结果变了） | 是 | 3.4：M1 改第 23 行 `r < 0` → `r <= 0`，**13 passed / 4 failed**，输入变化 `apply_discount(200, 0.0)` 从 200.00 变成抛 `ValueError`；M2 改第 5 行 `0.13` → `0.1301`，**14 passed / 3 failed**，`calc_tax(100,"general")` 13.00→13.01、`final_price(200,0.1,"general")` 203.40→203.42；M3 改第 41–42 行为"先税后折"，**17 passed / 0 failed（存活）**，补 `final_price(1.03,0.1,"general")` 后期望 1.05、实得 1.04，**1 failed** |
| ④ run.log 是原始输出 | 是 | `run.log` 由 `runlog.py` 逐段追加生成，每段带命令行、时间戳与 `[EXIT n]`；顺序为基线(13 passed)→17 条→M1→M2→M3(存活)→18 条→M3 被杀→终稿，未手改、未用截图代替。中文乱码已定位为子进程 cp936 输出所致，给子进程设 `PYTHONIOENCODING=utf-8` 后消除（见第 5 节） |
| ⑤ A1–A5 每一阶有证据 | 是 | A1 会用：第 6 节第 1 轮提示词四要素齐全（角色 / 输入 / 输出格式 / 约束）；A2 会审：3.5 的 A-01～A-03 逐条给规格依据与反例；A3 会约束：第 1 轮限定"只依据规格、不依据源码实现"，A-01/A-02 正是约束被突破处；A4 会让 AI 干活：第 3 轮的"覆盖率局限"落到 M3 实测（3.6）+ 第 5 节归因表；A5 会治理：`run.log` 的 8 段证据链、自带文件不动只改副本 `test_price_work.py`、AI 留痕四栏 ≥3 轮 |

**我给自己打的分**：：3 档（95/100）。扣分原因：② 里 `0.125` 没有单独立条，用的是同一判定点 100.015；另外"13 个空壳全绿"的基线无法重现（骨架在早期被就地填写，见 3.1 说明）。这两处不影响 ①③④⑤ 的完成度。

## 8. 附录

**附录 A：不变量与边界清单**

| 编号 | 函数 | 不变量 / 边界 | 依据 | 期望 |
|---|---|---|---|---|
| INV-1 | apply_discount | `amount=0` 结果为 0.0 | SPEC §1 | 0.0 |
| INV-2 | apply_discount | `rate=0` 返回原价（保留 2 位） | SPEC §1 | 200.0 |
| INV-3 | apply_discount | `rate=0.30` 合法，`rate=0.31` 抛 `ValueError` | SPEC §1 | 70.00 / 抛错 |
| INV-4 | apply_discount | `rate=-0.01` 抛 `ValueError` | SPEC §1 | 抛错 |
| INV-5 | apply_discount | `amount<0` 抛 `ValueError` | SPEC §1 | 抛错 |
| INV-6 | apply_discount | 结果按 ROUND_HALF_UP 保留 2 位（100.015→100.02） | SPEC §1 | 100.02 |
| INV-7 | calc_tax | general 税率 0.13，100 元 → 13.00 | SPEC §2 | 13.00 |
| INV-8 | calc_tax | agri 0.09 / service 0.06 | SPEC §2 | 9.00 / 6.00 |
| INV-9 | calc_tax | 未知品类（含 `"General"`）抛 `ValueError`，信息含 `unknown category` | SPEC §2、§4 | 抛错 |
| INV-10 | calc_tax | `amount<0` 抛 `ValueError` | SPEC §2 | 抛错 |
| INV-11 | final_price | 先折后税：200 元、0.1、general → 180 + 23.40 | SPEC §3 | 203.40 |
| INV-12 | final_price | 会员再减 5：100 元、general、会员 → 108.00 | SPEC §3 | 108.00 |
| INV-13 | final_price | 会员减到负数按 0：2 元、service、会员 → 0.00 | SPEC §3 | 0.00 |

**附录 B：`run.log`**（单独文件提交，完整原始输出，含每次运行的命令、时间戳与 `[EXIT n]`）
