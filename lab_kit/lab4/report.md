# 实验 4：Stub、Mock 与集成策略 实验报告

| 项 | 内容 |
|---|---|
| 姓名 / 学号 | 钟籽妍 / 3224004386 |
| 班级 | 软件工程卓越工程师班 |
| 实验环境 | Windows 11 · Python 3.12.7 · pytest 9.0.3 |
| 实验用时 | 4小时，分2次 |
| 提交日期 | 2026-12-30 |
| AI 使用 | 用了；有 3 轮AI 审查用于核对断言与三策略结论（见第 6 节）；所有运行结果由本人实跑后填入并核对 |

## 1. 任务与我的理解

这次实验分两部分。第一部分给 `OrderService` 写单元测试：用 Stub 把库存和通知两个外部依赖隔离，让下单逻辑能独立、可重复地测；再用 Mock 断言"依赖被调了几次、参数是什么"，并判断 Mock 有没有用过头。第二部分读 A→B→C 三层小系统，实跑自顶向下、自底向上、一次集成三种策略，比较"缺陷最早在哪一层被看见"。

我的理解是：Stub 和 Mock 不是互斥的两套工具，而是两种观察角度——**Stub 关注状态**（我让依赖返回什么，业务结果对不对），**Mock 关注交互**（该调的调了没有、次数和参数对不对）。两者都不能替掉被测对象本身；一旦把 `OrderService` 也替掉，测试就只是在验证自己设的返回值。这个实验真正要练的是"替身放在哪一层"的判断力，以及"缺陷暴露层级取决于断言放在哪一层"。

**本次实际动用的文件（只读依据 / 新建产物）**

- 只读依据：`SPEC.md`（R1–R7）、`app/order/service.py`、`app/order/clients.py`、`app/integration_demo/modules.py`、自带的 `tests/test_order_stub.py` 与 `tests/test_order_mock.py`。
- 新建产物：`tests/test_order_stub_work.py`、`tests/test_order_mock_work.py`、`overmock.md`、`integration.md`、`report.md`、`run.log`；辅助脚本 `integration_probe.py`、`runlog.py`。
- 没有改：`app/**`、`SPEC.md`、自带 `tests/**`、`pytest.ini`、`requirements.txt`。

**规格中我发现的模糊点 / 需求缺口**：

1. **`integration_demo` 没有规格，`parse_qty("0")` 的契约归属不清。** `SPEC.md` 只定义了 `order` 服务的 R1–R7，没有规定 `ModuleC.parse_qty` 对 `"0"` 究竟应该返回 `0`（解析成功，由 B 判业务非法）还是返回 `None`（解析层直接判非法）。代码里 C 返回 `0`，B 又写了一遍 `if qty <= 0: raise ValueError("qty must be > 0")`，于是"0 该在哪一层被拒"没有唯一答案。这直接决定了三策略的"最早暴露层级"——**不是书上说的"自底向上最早在 C 层发现"**，而是先在 C 还是 B 暴露，取决于你把断言/契约放在哪一层。这是本实验最值得记下的真问题。
2. **`NotifyClient.send` 返回 `False` 时怎么算，规格没定义。** 依赖契约写 `send(user_id, text) -> bool`，R5 只覆盖了"抛 `ConnectionError`"；实现只用 `try/except ConnectionError`，不检查返回值。若网关不抛异常而是返回 `False`，服务仍会返回 `notified=True`。规格没有说这种情况下 `notified` 应该是什么，这是 R4/R5 之间的需求缺口。
3. **`qty` 的类型/非整数、以及非 `ConnectionError` 的外部异常未定义。** R1 只约束 `qty <= 0`，没有规定 `qty=1.5`、字符串或 `None` 的行为；R5 只豁免通知的 `ConnectionError`，没有说明其他异常是传播还是吞掉、订单是否成立（AI 第 1 轮审出，已对照 SPEC R1/R3/R5/R7 核对）。

## 2. 环境与准备

```text
$ python -V
Python 3.12.7

$ python -m pip list
# 完整列表见 run.log；下面只摘录与本次实验相关的行
coverage           7.18.1
Flask              3.1.3
pytest             9.0.3
pytest-cov         7.1.0
requests           2.34.2
```

- 起步时遇到的第一个问题及解决：Python/pytest 环境本身无问题；DSH 会话里的 shell 因 Windows 工作区权限受限，改用本机终端执行（见第 5 节）；`run.log` 用 `runlog.py` 以 UTF-8 写入，避免 PowerShell 重定向写成 UTF-16LE。
- 自检结果：`python lab_kit/check_env.py --no-ui` → 汇总: PASS 12 / FAIL 0 / SKIP 0

## 3. 过程与数据（本次实验的核心，占分最多）

### 3.1 基线（动手之前）

```text
$ python -m pytest -q tests/test_order_stub.py tests/test_order_mock.py
......                                                                                                                        [100%]
```

> 注：`pytest.ini` 里已有 `addopts = -q`，命令再带 `-q` 会变成 `-qq`，pytest 在 `-qq` 下不打印 `X passed` 汇总行；点号数即通过数，退出码见 `run.log` 的 `[EXIT 0]`。本实验四段 pytest 输出分别是 6/8/6/20 个点，对应 6/8/6/20 passed。
>
> 说明：工作副本在基线前已经创建，所以这里**显式只跑自带的两个文件**来复现"动手前"的状态，等价于当时 `tests/` 下只有这两份文件。

我这时的判断：自带骨架 4 条 Stub 只断言返回值/异常，既没有验证"失败时依赖没被调用"，也没有验证"通知恰好 1 次"；Mock 版 2 条里有 1 条是把 `OrderService` 自己 Mock 掉的反面例子，永远会绿。所以这 6 条全绿只能说明测试能被收集、能跑通，**不能说明 R1–R7 被测到了**。

### 3.2 我做了什么（按步骤，一步一条）

| 步骤 | 我改/加了什么 | 为什么这么改 | 结果（数字） |
|---|---|---|---|
| 1 | 新建 `tests/test_order_stub_work.py`（自带骨架不动），共 8 条：正常返回三键、库存参数原样传递、通知恰好 1 次、两位小数格式、库存不足且不发通知、`qty=0`、`qty=-1`、通知超时仍创建订单 | 自带 4 条缺 R1 的负值、R2 的"不发通知"、R3 的 `%.2f`、R4 的"恰好一次"；补成 ≥6 条并覆盖两条失败路径 | 8 passed |
| 2 | 新建 `tests/test_order_mock_work.py`，共 6 条交互断言：`reserve` 次数/参数、`send` 次数/参数、`qty=0` 零交互、库存不足不通知、通知超时仍返回 created、被 mock 反面例子的正确版 | 用交互断言抓"该发没发/多发/传错参数"；被测对象保持真实 | 6 passed |
| 3 | 写 `overmock.md`：7 条清单（第 2 轮 AI 审查后分为 4 条真过度 Mock O1/O2/O6/O7 + 3 条 Mock 不足对照 O3/O4/O5）+ 4 问判断法 + 改法示范 | 过度 Mock 至少要 4 条，且要能说清"掩盖了哪段真实逻辑"；同时区分"过度 Mock"和"Mock 不足" | 7 条（其中真过度 Mock 4 条，见 3.3 与 `overmock.md`） |
| 4 | 用 `integration_probe.py` 实跑三种策略，输入 `sku="S"`、`qty_text="0"` | 三策略的"最早暴露层级"必须实跑，不能抄教材 | 自顶向下未暴露；自底向上、一次集成均为 B 层（见 3.4 表） |
| 5 | 全量回归：`python -m pytest -q` | 确认自带骨架 + 工作副本一起跑的结果 | 20 passed |

### 3.3 关键数据表

#### A. Stub 与 Mock 的分工（状态 vs 交互）

| 维度 | Stub（本实验：手写 `StubInventory` / `StubNotify`） | Mock（`unittest.mock.Mock`） |
|---|---|---|
| 关注点 | **状态**：把依赖摆成某个状态，让业务逻辑真实执行，再看结果 | **交互**：依赖被调了几次、参数是什么、有没有被调 |
| 本实验例子 | `StubInventory(ok=False)` 让预占失败，断言抛 `OrderError("out of stock")` 且 `notify.calls == []` | `notify.send.assert_called_once()` + `call_args` 校验 `user_id` 与 `"16.50"` |
| 抓得住的缺陷 | 返回值/状态错：`total` 算错、`notified` 标错、库存失败仍返回 created、`qty<=0` 没拦 | "该发没发/多发/传错参数"：漏发通知、重复发送、`user_id` 传错、金额格式不对 |
| 抓不住的缺陷 | 如果代码漏调 `notify.send` 却返回 `notified=True`，**只看返回值**的 Stub 测试会绿（除非 Stub 同时记录调用） | 如果返回值错但交互符合预期（例如 `total` 算错、通知照发），交互断言抓不到 |
| 本实验的文件 | `tests/test_order_stub_work.py`（8 条） | `tests/test_order_mock_work.py`（6 条） |

#### B. 用例条数与实跑结果

> 用例条数是文件里的**设计条数**；实际收集/通过数一律以 `run.log` 为准。

| 项 | 基线（自带骨架） | 工作副本（新增） | 终稿合计 |
|---|---|---|---|
| Stub 用例 | 4 | 8 | 12 |
| Mock 用例 | 2（含 1 条反面例子） | 6 | 8 |
| 合计 | 6 | 14 | 20 |

- 基线实跑：6 passed
- 工作副本实跑：Stub 8 passed、Mock 6 passed
- 全量实跑：20 passed

#### C. 过度 Mock / Mock 不足清单（完整版见 `overmock.md`）

判断法（详细版在 `overmock.md` 第 1 节）：①被测对象还是真的吗？②替身替的是外部边界，还是要验证的业务逻辑？③把被测代码改错，这条测试还会绿吗？④断言的是可观察行为，还是自己设的返回值/实现细节？——第①问答"是"或第③问答"会"，基本就是过度 Mock。第 2 轮 AI 审查后又补了两条：**白名单判据**（只允许替换 `InventoryClient.reserve` / `NotifyClient.send`）和**证据链判据**（必须经真实 `OrderService.place_order`，禁止直接断言桩自身的 `return_value`/`side_effect`）。

**分类（第 2 轮 AI 审查后确认）**：O1、O2、O6、O7 是**真过度 Mock**（4 条，满足 ≥4）；O3、O4、O5 的位置是对的（只替外部依赖），但断言/替身过松，属于 **Mock 不足**，保留在表中作对照，不与"过度 Mock"混称。

| 编号 | 写法 | 掩盖了哪段真实逻辑 / 抓不到什么 | 正确做法 |
|---|---|---|---|
| O1（过度） | 把被测对象自己 Mock 掉：`svc = Mock(); svc.place_order.return_value = {"status": "created"}`（自带骨架的反面例子） | `place_order` 一行没跑，R1/R2/R3/R5 全没验证；改坏 service 也绿 | 保留真实 `OrderService`，只 Mock 两个依赖 |
| O2（过度） | `patch("app.order.service.OrderService")` 替换被测类/整个业务模块 | 被测逻辑被整体替换，测试通过不能证明真实模块正确 | 不 patch 被测模块，只隔离 `InventoryClient`/`NotifyClient` |
| O3（Mock 不足） | 只设 `inv.reserve.return_value = True`，不校验调用次数和参数 | 传错 sku/qty、重复调用、方法名写错都发现不了 | 补交互断言：`assert_called_once()` + 兼容位置/关键字的参数校验（AI 第 1 轮建议） |
| O4（Mock 不足） | 用返回值断言代替交互断言：只 `assert r["notified"] is True` | 漏发通知/重复发送时测试仍然绿 | `notify.send.assert_called_once()` + 校验 `user_id`/金额（兼容位置/关键字） |
| O5（Mock 不足） | 裸 `Mock()` 不带 `spec` | 签名/方法名变化不会报错，替身把契约放松成"什么都有、什么都收" | `Mock(spec=InventoryClient)` 或手写 Stub |
| O6（过度） | 自证式断言：`notify.send.return_value = True` 再断言它返回 True | 断言的是自己设的桩值，不是 `OrderService` 的行为 | 让真实 `OrderService` 调依赖，再断言调用记录与返回值 |
| O7（过度） | 把业务计算也 Mock 掉：直接把 `total` 固定成期望值 | `total = qty * unit_price` 与 `"%.2f"` 没执行，R3 的两位小数缺陷被掩盖 | 只在外部边界 Mock，金额计算/格式化走真实代码 |

#### D. 一条"返回值断言抓不到交互缺陷"的实测思路

见 3.5 节（这是本实验的第二个重点，不是靠跑一个数字，而是靠"删掉一行、看哪些测试还绿"来验证）。

### 3.4 三种集成策略实跑对比

输入固定为 `sku="S"`、`qty_text="0"`（正常对照用 `qty_text="1"`）；探针是 `integration_probe.py`，命令与原始输出见 `run.log` 中 `integration_probe.py` 那一段。

| 策略 | 需要的桩数 | 该缺陷最早暴露的层级 | 暴露时能否定位到 C | 适用条件 |
|---|---|---|---|---|
| 自顶向下 | 1（StubB） | **未暴露**（StubB 把 B/C 挡掉，A 只拿到 `'stub'`） | 否 | 高层逻辑先稳定、接口未定，可先用桩确认入口契约 |
| 自底向上 | 0 | **B 层**（单独测 C 只返回 0、不报错；真实 C 接入 B 时 B 抛异常，第一次可见差异） | 能（刚接入的就是 C，回溯一层即可） | 底层模块先成熟、接口稳定 |
| 一次集成 | 0 | **B 层**（异常从 B 抛出、经 A 传到顶层） | 需回溯（顶层只看到 `ValueError`） | 系统小、想尽快看到整体 |

实跑现象（逐条从 `run.log` 摘录，不要手抄改数）：

- 自顶向下：`ModuleA(b=StubB()).submit("S", "0")` →  {'line': 'stub'}
- 自底向上：`ModuleC().parse_qty("0")` → 0；`ModuleB().build_line("S", "0")` →  ValueError: qty must be > 0；`ModuleA().submit("S", "0")` → ValueError: qty must be > 0
- 一次集成：`ModuleA().submit("S", "0")` → ValueError: qty must be > 0
- 正常对照（`qty_text="1"`）：`ModuleC().parse_qty("1")` → 1；`ModuleB().build_line("S", "1")` → `'S x 1'`；`ModuleA().submit("S", "1")` → `{'line': 'S x 1'}`

我这时的判断：一次集成看起来最快，是因为三个模块一起跑、一次就看到了 `ValueError`；但对定位最不友好，因为 A 只是入口、不校验数量，顶层能看到的只有 B 抛出的 `ValueError: qty must be > 0`，异常信息里没有 C 的痕迹。把 A/B/C 同时接入后，要判断"0 是 C 解析出来的 0，还是 B 的校验口径"，必须回读 B 和 C；而自底向上是刚把真实 C 接进 B 就出现异常，手里只有 B、C 两个模块，回溯一层就能定位到 `parse_qty`。另外，单独测 C 只返回 0、不报错——**打印 0 不等于测试失败**，没有规格/断言就没有"暴露"；所以"缺陷最早暴露在 C 层"的说法不成立。

### 3.5 返回值断言抓不到交互缺陷（本实验的第二个重点）

把 `app/order/service.py` 第 26 行的 `self.notify.send(...)` 删掉、但保留 `return {"status": "created", "notified": True, ...}`（只是反事实推理，实验里没有真的改 `app/`）：

- 只断言返回值的测试**仍然全绿**：`status`、`notified`、`total` 一个字段都没变。自带 Stub 测试、`test_normal_order_returns_three_fields` 都发现不了。
- 能抓住的只有两种断言：① Stub 同时记录调用（`notify.calls == []` 会失败）；② Mock 的交互断言 `notify.send.assert_called_once()`。
- 反向也成立：如果 `total = qty * unit_price` 算错、但通知照样只调一次、参数里金额格式也只是"含总额"，只做交互断言的测试会绿，必须靠返回值断言补上。

所以：**返回值断言抓"结果错"，交互断言抓"该发没发 / 多发 / 传错参数"；两者互补，不能互相替代。** 本实验的 R1（不调用）、R2（不发通知）、R4（恰好 1 次）都是"副作用"条款，必须用调用记录或 Mock 交互断言来验证。

### 3.6 契约归属：比"哪个策略更早"更值得说的问题

三策略的差异，表面上是"哪个策略最先报错"，实质是**你在哪一层放了能发现差异的断言**。

- `ModuleC.parse_qty` 的契约没有规格化：`"0"` 该返回 `0` 还是 `None`，决定了"0 非法"这条规则的归属。现在 C 返回 `0`，B 又写了一遍 `qty <= 0` 的校验，同一条规则被写了两遍，**归属不清**。
- 因此单独测 C 时，只要断言不是"该返回 `None`"，就不会失败；C 层究竟有没有缺陷，取决于你拿什么当契约。把"缺陷最早暴露在 C 层"当成自然结论，等于把"我以为的契约"当成了规格。
- 改法（二选一，并把契约写进规格/注释，且只保留一处校验）：
  - **方案 A**：`parse_qty` 只接受正整数，`<=0` 返回 `None`；B 只保留 `qty is None → "bad qty"`。
  - **方案 B**：`parse_qty` 只做解析（`0` 合法返回 `0`），"数量必须 > 0"归 B，并在 B 的规格里写清，删掉/明确 C 不做业务校验。

### 3.7 图表 / 截图

- 本实验不需要控制流图/覆盖率图；证据为 `run.log` 的原始输出与第 3.4 节实跑现象。
- （可选）把 `integration_probe.py` 的输出截图或文字摘录粘贴到 `integration.md`。

## 4. 结论与判断

Stub/Mock 的价值不在于"让测试变绿"，而在于把外部依赖变成可控输入、把不可见的交互变成可断言的事实：**返回值断言只能证明"结果看起来对"，抓不到"该发的通知没发"；交互断言能证明"该调的调了"，却抓不到"调了但结果算错"。** 本实验里 R1/R2/R4 是副作用条款，只断言返回值的测试会把漏发通知、库存失败仍通知这类缺陷放过去；反过来，只有 `assert_called_once()` 也不能替代对 `total`、`notified` 的断言。

第二个判断是**契约归属**：`integration_demo` 的 `parse_qty("0")` 该返回 `0` 还是 `None` 没有规格，B 又重复校验，导致"缺陷最早暴露层级"取决于你在哪一层放了断言，而不是代码自然暴露。不先把契约钉死，三策略对比就只是在比较"我把断言放哪"。

结合 3.4 的实跑数据，本项目 `integration_demo` 更适合**自底向上**：系统只有三层、C 是纯函数，按 C→B→A 接入时每一步只增加一个真实模块；本次 `parse_qty("0")` 单独测只返回 0、不报错，真实 C 接入 B 后 B 才抛出 `ValueError: qty must be > 0`，异常出现时范围只在 B 与刚接入的 C 之间，回溯一层即可定位。自顶向下用 StubB 会把 B/C 整段挡掉（A 只拿到 `'stub'`），缺陷要到很晚才会露头；一次集成虽然最快看到异常，但顶层 A 只看到 B 抛出的同一个异常，必须回读 B/C 才能知道是 C 的返回值问题。前提仍是先按 3.6 把 `parse_qty` 的契约写清，否则"最早暴露层级"只是断言位置的倒影。

补充：第 3 轮 AI 审查主张"一次集成更适合这个 demo"（理由是 A 一调就在 B 抛错、最快看到异常）；我核对 `run.log` 后保留**自底向上**作为本文的主结论，但接受其"一次集成暴露更快"这一点：若只以"最快看到异常"为目标，一次集成也成立；本报告把"暴露后能否定位"作为主要判据，所以选主自底向上。

## 5. 问题、卡点与归因

| 问题 | 我一开始以为 | 真正原因 | 怎么确认的 |
|---|---|---|---|
| 本会话执行 `pwsh` 报 `windows-acl workspace grant failed ... grantWrite(D:\zzz\test\00)` | 以为实验环境或 Python 坏了 | DSH 沙箱给工作区设置 Windows 文件权限失败，命令根本没启动；读/写/搜索工具不受影响 | 对照 `agent5.md` §3.2 第 9 条；换本机终端（或切完全权限）可正常执行 |
| `run.log` 用 PowerShell `>` 重定向后打开是"二进制" | 以为 pytest 输出有乱码 | PowerShell 5.x 的 `>` 默认写 UTF-16LE | 文件里大量 `00` 字节；改用 `runlog.py` 以 UTF-8 写入后正常 |
| 自带骨架 6 条全绿 | 以为 R1–R7 都测到了 | 4 条 Stub 只看返回值/异常，没有"依赖没被调用/恰好一次"的断言；Mock 版有一条把被测对象自己 Mock 掉的反面例子，永远绿 | 读源码 + 对照 SPEC 的 R1/R2/R4；看反事实改动"删掉通知"能否被发现（3.5 节） |
| "缺陷最早暴露在 C 层"（手册示例表里这么写） | 以为自底向上一定先发现 | C 的 `parse_qty("0")` 只返回 0、不报错，没有规格/断言就没有失败；差异要到 B 的 `qty <= 0` 校验才可见，这是**契约归属不清** | 对照 `run.log` 第 78–105 行的探针段：C → `0`，B/A → `ValueError: qty must be > 0`；见 3.4 节 |
| `NotifyClient.send` 返回 `False` 时订单怎么算 | 以为 R5 已经覆盖所有通知失败 | R5 只覆盖抛 `ConnectionError`；实现不检查返回值，`-> bool` 的 False 分支没有规格 | 读 `SPEC.md` R4/R5 与 `clients.py`、`service.py` 的 `try/except`；无对应测试 |
| `pytest` 输出只有点号、没有 `6 passed` 汇总行 | 以为 pytest 没跑完、统计丢了 | `pytest.ini` 的 `addopts = -q` 加命令行 `-q` 变成 `-qq`，pytest 在 `-qq` 下不打印 summary；点号数就是通过数，退出码 0 | 数点核对：基线 6、Stub 8、Mock 6、全量 20，四段均 `[EXIT 0]`（`run.log` 第 58–76 行）；以后不加 `-q` 即可看到 `X passed` |
| AI 第 1 轮审查出 Mock 断言过严/漏测 | 以为 6 条 Mock 已覆盖 R1–R7 | AI 指出 `assert_called_once_with`/`kwargs=={}` 把"位置调用"当契约（SPEC 只给 `reserve(sku,qty)`/`send(user_id,text)` 签名）、Mock 版缺 `qty<0`、`send` 返回 False 缺规格 | 逐条对照 SPEC R1–R7 与两份测试源码；见第 6 节第 1 轮；未改已跑测试（避免 run.log 与用例不一致） |

## 6. AI 使用记录（诚实填，不扣分；隐瞒才扣分）

| 轮次 | 我的提示词（原样） | AI 原始输出（关键部分） | 我改了什么、为什么 | 我怎么核对的 |
|---|---|---|---|---|
| 1 | "你是资深 Python 测试工程师。附件是 lab4 的 SPEC.md（唯一需求依据，R1–R7）以及我的两份测试文件 tests/test_order_stub_work.py、tests/test_order_mock_work.py。请只依据 SPEC、不依据实现细节，逐条审查：1) 每条用例对应哪条 R；2) 哪些断言把实现细节（如完整中文文案、内部调用顺序）当成了契约；3) 哪些 R 的副作用（如不调用、恰好 1 次、不发通知）没有被断言；4) 哪些缺陷是返回值断言抓不到的，需要交互断言；5) 指出至少 2 个规格缺口并给出 SPEC 条款依据。用表格输出四列：用例、对应 R、判定（对齐/过严/漏测/错误）、理由。不要改我的代码，不要引入 SPEC 之外的规则。请用中文回答。" | 审了 14 条用例：Stub 8 条大体对齐（正常返回三键/R3、库存参数/R3、通知/R4、小数/R3、缺货/R2、qty=0/R1、qty<0/R1、通知失败/R5；其中 `result == 三键` 判"轻度过严"）；Mock 的 `assert_called_once_with`/`kwargs=={}`/`args[]` 被判定"假定位置参数、过严"；`test_corrected_version_of_overmocked_example` 因 `notify.send.return_value` 未设 True 判"错误/兼过严"；指出 Mock 版缺 `qty<0`、缺 `send` 返回 False、缺非 ConnectionError 异常/非整数 qty 规格；列出返回值断言抓不到的 4 类缺陷：`qty<=0` 仍调用依赖、库存失败仍通知、通知重试多次、库存重试。 | 测试代码未改（run.log 已定，避免证据与用例不一致）；采纳并写入：第 1 节补 `qty` 非整数/非 ConnectionError 缺口，第 5 节补 AI 审查行；不采纳"返回三键过严"（R6 明确列三键）与"正确版用例错误"（R5 只以 ConnectionError 判 `notified`，`send.return_value` 不影响当前断言；但认可应设 True 以贴合契约）；Mock 位置参数过严、缺 `qty<0` 用例作为已知改进点记录。 | 逐条对照 SPEC R1–R7 与两份测试源码；确认"位置调用"不是 SPEC 契约、`result` 三键是 R6 明示、R5 只以异常判 `notified`；用 `run.log` 点数核对 8/6 条通过。 |
| 2 | "你是资深 Python 测试工程师。附件是我的 overmock.md 和 lab4 的 SPEC.md。请只依据"被测对象 OrderService 必须真实执行、只允许替换 InventoryClient/NotifyClient 两个外部边界"这一标准，审查我的过度 Mock 清单和判断法：1) 逐条判断 O1–O7 是否真的算过度 Mock；不算的，说明它属于"Mock 不足"还是"断言过严/过松"；2) 我的 4 问判断法缺了什么？请补 1–2 条可操作的判据；3) 给出一段"过度 Mock"的 pytest 代码和对应的正确改法（只改测试，不改 app/）。输出四列：编号、判定、理由、建议。结论要能对应到 overmock.md 的具体条目。请用中文回答。" | O1/O2/O6/O7 判为真过度 Mock；O3/O4/O5 不算过度 Mock，属 Mock 不足/断言过松/替身过松；4 问判断法缺"白名单"（只允许替换 `InventoryClient.reserve`/`NotifyClient.send`）和"证据链"（必须经真实 `OrderService.place_order`，禁止直接断言 mock 自身 `return_value`/`side_effect`）两条；给出过度 Mock 示例（Mock 掉 `OrderService` + `total`）和正确改法（真实 `OrderService` + `Mock(spec=...)` + 返回值/交互断言，兼容位置/关键字参数）。 | 采纳分类：在 `overmock.md` 与报告 3.3 C 标注 O1/O2/O6/O7 为 4 条真过度 Mock、O3/O4/O5 为 Mock 不足（保留对照）；把白名单/证据链两条判据写进 `overmock.md` 第 1 节；`overmock.md` 的改法示范采纳 `Mock(spec=...)` 和兼容位置/关键字的参数校验；测试代码未改（保持 run.log 一致），工作副本的 spec/参数形式作为已知改进。 | 对照 SPEC 与 `overmock.md` O1–O7，逐条看是否替换 `OrderService`；确认 O3/O4/O5 的 Mock 位置正确但断言/替身过松、O6 是直接断言桩自身；把 4 问与新判据对照实际测试文件；用 `run.log` 的 6 条 Mock 通过数核对。 |
| 3 | "你是资深 Python 测试工程师。下面是一个三层系统 A→B→C 的实跑输出（输入 sku="S"、qty_text="0"），已知该 demo 的缺陷是 parse_qty("0") 返回 0 而不是 None：自顶向下（用 StubB 替换 B）：ModuleA(b=StubB()).submit('S','0') -> {'line': 'stub'}；自底向上：ModuleC().parse_qty('0') -> 0，ModuleB().build_line('S','0') -> ValueError: qty must be > 0，ModuleA().submit('S','0') -> ValueError: qty must be > 0；一次集成：ModuleA().submit('S','0') -> ValueError: qty must be > 0；正常对照：ModuleC().parse_qty('1') -> 1，ModuleB().build_line('S','1') -> 'S x 1'。另外：SPEC 只定义了 OrderService 的 R1–R7，没有给 integration_demo 写规格；ModuleC.parse_qty 对 "0" 返回 0，ModuleB 又有 if qty <= 0: raise ValueError("qty must be > 0")。请只根据上面的输出和说明回答：1) 三种策略下，该缺陷最早在哪一层暴露？给出输出依据；2) 为什么"缺陷最早暴露在 C 层"不成立？3) "契约归属不清"具体指哪条规则归哪一层？给出两种可落地的改法；4) 综合数据，本项目更适合哪种集成策略，理由是什么？不要引入输出中没有的规则，不要照抄"自底向上最早发现"这类教材结论。请用中文回答。" | 自顶向下未暴露（A 只拿 `{'line': 'stub'}`）；自底向上 B 层（先测 C 只返回 0、不报错，再测 B 抛 `ValueError: qty must be > 0`）；一次集成 B 层（由 A 调用触发，异常源在 B）；C 单独无失败信号，结论是"缺陷在 C、最早失败信号在 B"；契约归属是 `qty<=0` 的非法性判定归 C 解析层还是 B 构建层，给两种改法（归 C：`parse_qty("0")->None`；归 B：C 只解析、B 校验）；AI 认为一次集成更适合该 demo（最快暴露），自底向上逐层成本更高。 | 在 4 节补充限定：若只以"最快暴露"为目标，一次集成也成立；保留自底向上为本文主结论（以"暴露后能否定位"为主要判据，异常在刚接入 C 的 B 处出现、现场只有 B/C）；3.4 表与 3.6 不改，与 AI 对层级和契约归属的判断一致。 | 对照 `run.log` 第 78–105 行：top-down 只有 stub，C 单独只有 0，B/A 抛 ValueError；确认 C 没有失败信号、最早失败在 B；对照 SPEC 确认 `integration_demo` 无规格；AI 的"一次集成更适合"与报告主结论不同，按定位优先保留自底向上并补限定。 |

> 说明：上面 3 条就是**另开的独立三轮**（不含与出题 AI 的本次对话）；第 1、2 轮用附件（SPEC/测试文件/overmock），第 3 轮把探针输出嵌在提示词里。AI 原文较长，表中摘录关键部分；采纳前均按 SPEC 和 `run.log` 核对。

## 7. 自评（对着评分要点逐条打勾）

| 评分要点 | 做到了吗 | 证据在哪（小节/文件/行） |
|---|---|---|
| ① Stub 与 Mock 分工说清（状态 vs 交互） | 是 | 3.3 A 表；`tests/test_order_stub_work.py`（8 条状态/副作用断言）；`tests/test_order_mock_work.py`（6 条交互断言） |
| ② 能指出"返回值断言抓不到交互缺陷" | 是 | 3.5 节；3.3 C 表 O4；反事实改动"删掉 `notify.send` 但保留返回" |
| ③ 过度 Mock 至少 4 条且给判断法 | 是（真过度 Mock 4 条：O1/O2/O6/O7；另列 O3/O4/O5 为 Mock 不足） | `overmock.md` 第 1 节 6 条判据 + 第 2 节分类；3.3 C 表；第 6 节第 2 轮 |
| ④ 三策略给出缺陷最早暴露层级 | 是 | 3.4 表 + `run.log` 第 78–105 行 `integration_probe.py` 段；`integration.md` |
| ⑤ 指出"契约归属不清"这个真问题 | 是 | 1 节模糊点 1；3.6 节；4 节第二段 |

**我给自己打的分**：3 档（95/100），扣分原因：AI 第 1 轮指出 Mock 断言把位置参数当契约、Mock 版缺 `qty<0` 用例，本次未改已跑测试（保持 run.log 与用例一致），作为已知改进点；其余五项评分要点均有实跑/文本证据。

**A1–A5 自评**（本实验课程能力点用到 A1、A2）：

| 能力阶 | 做到了吗 | 证据 |
|---|---|---|
| A1 会用（提示词有角色/输入/输出格式/约束） | 是 | 第 6 节 3 条提示词：均给出角色（资深 Python 测试工程师）、输入（SPEC/测试文件/overmock/run.log 输出）、输出格式（四列表格）、约束（不引入 SPEC 外规则、不改 app/）；第 3 轮还把探针输出直接嵌进提示词 |
| A2 会审（每条 AI 输出至少核 1 个事实） | 是 | 第 6 节每轮都写了核对方式：第 1 轮按 SPEC R1–R7 与两份测试源码，第 2 轮按 SPEC 与 overmock.md O1–O7，第 3 轮按 run.log 探针段；人工复核后再决定采纳/不采纳 |
| A3–A5 | 本实验未用到 | — |

## 8. 附录

### 附录 A：用例清单（设计预期；实际结果见 `run.log`）

**Stub 版 `tests/test_order_stub_work.py`**

| 编号 | 用例 | 对应规格 | 断言要点 | 实跑结果 |
|---|---|---|---|---|
| S1 | `test_normal_order_returns_three_fields` | R3、R6 | 返回三个键，`status="created"`、`notified=True`、`total=20.0` | passed |
| S2 | `test_inventory_receives_exact_sku_and_qty` | R3 | `reserve` 收到 `("SKU-1", 2)` | passed |
| S3 | `test_success_notifies_once_with_user_id_and_amount` | R4 | 成功发送 1 次，`user_id="u1"`，文案含 `20.00` | passed |
| S4 | `test_decimal_amount_shows_two_decimal_places` | R3 | `total=16.5`，文案含 `16.50` | passed |
| S5 | `test_out_of_stock_raises_and_does_not_notify` | R2 | 抛 `out of stock`；通知 0 次 | passed |
| S6 | `test_qty_zero_raises_without_touching_dependencies` | R1 | 抛 `qty must be positive`；库存/通知 0 次 | passed |
| S7 | `test_negative_qty_raises_without_touching_dependencies` | R1 | 负数同上 | passed |
| S8 | `test_notify_failure_still_creates_order` | R5 | `notified=False`、`total=10.0`；`send` 尝试 1 次但无成功发送 | passed |

**Mock 版 `tests/test_order_mock_work.py`**

| 编号 | 用例 | 对应规格 | 交互断言要点 | 实跑结果 |
|---|---|---|---|---|
| M1 | `test_reserve_called_once_with_exact_arguments` | R3 | `reserve.assert_called_once_with("SKU-2", 3)` | passed |
| M2 | `test_notify_called_once_with_user_id_and_formatted_amount` | R4 | `send` 1 次，`user_id="u9"`，文案含 `16.50` | passed |
| M3 | `test_qty_zero_has_no_interaction_at_all` | R1 | `reserve`、`send` 均未调用 | passed |
| M4 | `test_out_of_stock_does_not_send_notification` | R2 | `reserve` 1 次，`send` 未调用 | passed |
| M5 | `test_notify_timeout_still_returns_created` | R5 | 抛 `ConnectionError` 仍 `created`，`notified=False`，`send` 1 次 | passed |
| M6 | `test_corrected_version_of_overmocked_example` | R6、R4 | 真实 `OrderService` + Mock 依赖，返回值与调用都对 | passed |

### 附录 B：`run.log`（单独文件提交）

`run.log` 由 `runlog.py` 逐段追加生成，每段带时间戳、命令行与 `[EXIT n]`，未手改、未截图代替。应包含：环境（`-V`、`pip list`、`check_env`）→ 基线 → Stub 副本 → Mock 副本 → 全量 → `integration_probe.py`。
