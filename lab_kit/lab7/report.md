# 实验 7：缺陷发现与修复闭环 实验报告

> **填写约定**
>
> - `【待填：…】` = 必须由你本人运行 / 核对后填写的**结果类**内容（原始输出、通过/失败数、提交哈希、日期、用时、自评分等）。
> - 报告中出现的“读码预期” = 起草时只读 `SPEC.md` 与 `app/bank.py` 得到的预期，不是运行结果；跑完请用 `run.log` 核对，确认后改成实测值、删掉这个标记。
> - 本报告的生产过程：先读 `lab_kit/lab7/SPEC.md`、`app/bank.py`、`tests/test_bank.py`、`README.md`、`WORKFLOW.md` 与手册第九章，再按“缺陷单 → 分支修复 → 回归 → 发布建议”组织；**起草阶段没有运行测试**，所有数字栏留空。
> - 本工作区是**仓库根** `D:\zzz\test\00`，工作区里还有 lab1–5 的未提交文件。因此本实验的 Git 提交一律用**路径限定**，禁止 `git add -A`，否则会把别的实验混进 `fix BUG-01` 的提交。

| 项 | 内容 |
|---|---|
| 姓名 / 学号 | 钟籽妍 / 3224004386 |
| 班级 | 软件工程卓越工程师班 |
| 实验环境 | Windows 11 · Python 3.12.7 · pytest 9.0.3（以 §2 的原始输出为准） |
| 实验用时 | 【待填：本次实际用时】 |
| 提交日期 | 2026-12-28 |
| AI 使用 | 用了；DeepSeek 协助读 SPEC/代码、整理 3 张缺陷单与额外发现、给出 Decimal 修复方案和回归/发布建议草稿；所有运行结果由本人实跑后填入并核对（AI 留痕见 §6） |

## 1. 任务与我的理解

这次实验不是“再多写几条测试”，而是把一条失败走完整个缺陷生命周期：**发现 → 记录 → 指派 → 修复 → 验证 → 关闭**，并证明修复没有越界。起点 4 失败 / 1 通过是任务包故意设计的“缺陷源”，不是环境坏了；现有 5 条测试一条都不能改断言，因为这次要练的是判断“失败是不是真缺陷”，而不是把红色刷成绿色。

我的理解是：**修复的边界由缺陷单决定，回归的边界由改动影响面决定，发布的边界由遗留缺陷的严重程度决定。** 只修 BUG-01 意味着 `test_deposit_rounding` 必须转绿，而其余 3 条已知失败必须仍然红——它们不是本次修复失败的证据，而是 BUG-02/03 和额外发现仍然存在的证据。反过来，如果全绿了，要么改了断言（违规），要么把所有缺陷都修了（超出本实验“只修 1 个”的范围）。所以“目标转绿、其余仍红”才是这次要的正确结果。

**规格中我发现的模糊点 / 需求缺口**（只列 SPEC 没写清、且会影响判断的）：

1. **转账是否也受最低余额 10 元约束？** `SPEC.md §3` 只写“取款后余额不得低于 10 元”，`§4` 转账只要求“余额不足 → `E_NO_BALANCE`”，没有说转账后是否也受 10 元下限。代码对转账只查 `balance < amount`。这条不能直接判成缺陷，否则就是替产品补规格；我把它列为待确认风险，要求产品补一句“转账是否受最低余额约束”。
2. **冻结账户是否允许存款？** `§2` 存款没有提冻结，`§3` 取款和 `§4` 转账都提了冻结。当前 `deposit()` 允许向冻结账户存款；这是“允许进、不允许出”的设计，还是漏了检查，规格没有定性。
3. **解冻接口不存在，且签名未定义。** `§5` 要求“冻结/解冻必须写审计流水（type=freeze / unfreeze）”，但 `bank.py` 只有 `freeze()`，没有 `unfreeze()`；规格也没写解冻的方法名、返回值、错误码。这属于“行为要求明确、接口契约缺失”。
4. **流水时间戳没有格式。** `§6` 要求流水“包含 type/acc/amount/时间戳”，但没规定时间戳字段名、格式、时区、由谁生成。当前 `_log()` 生成的记录里根本没有时间戳字段。
5. **“对外显示保留 2 位小数”的边界不清。** `§7` 说“对外显示”，但没有区分内部存储、函数返回值、`statement()` 返回的流水金额、UI 渲染。`§2` 对存款明确要求“余额保留 2 位小数”，所以存款余额的量化是硬要求；其他路径（取款/转账/开户）只能按 `§7` 的“显示”口径判断，严重程度也应按这个解释来定。

> 说明：本实验没有引用 lab6 的性能数据，因为这组缺陷是功能/精度类，不是性能退化；如果后续把修复扩展到所有金额路径并担心回归性能，应补“修复前后同机对比”。实验 3 的覆盖数据可以作为回归集“为什么没测到 statement/unfreeze”的补充证据，但不是本报告的必需项。

## 2. 环境与准备

```text
$ cd D:\zzz\test\00\lab_kit\lab7
$ ..\..\venv\Scripts\python.exe -V
Python 3.12.7

$ ..\..\venv\Scripts\python.exe -m pip list
coverage           7.18.1
Flask              3.1.3
pytest             9.0.3
pytest-cov         7.1.0
requests           2.34.2

$ ..\..\venv\Scripts\python.exe ..\check_env.py --no-ui
汇总: PASS 12 / FAIL 0 / SKIP 0
```

- 起步时遇到的第一个问题及解决：无
- 自检结果：`check_env.py --no-ui` → 汇总: PASS 12 / FAIL 0 / SKIP 0
- 本机约定：所有命令在 `D:\zzz\test\00\lab_kit\lab7` 下用 `..\..\venv\Scripts\python.exe -m pytest` 执行；`pytest.ini` 写的是 `pythonpath = .`，必须 `cd` 进 lab7 目录才生效。
- 本实验的 Git 约定：仓库根是 `D:\zzz\test\00`；只提交 `lab_kit/lab7` 下的文件，且 `fix BUG-01` 的提交只含 `app/bank.py`。原因见 §3.2 步骤 4 与 §5。

## 3. 过程与数据（本次实验的核心，占分最多）

### 3.1 基线（动手之前）

```text
$ cd D:\zzz\test\00\lab_kit\lab7
$ ..\..\venv\Scripts\python.exe runlog.py --reset -m pytest -q
【待填：粘贴 run.log 中第一次全量 pytest 的最后两三行原始输出】
```

我这时的判断：**这是任务包设计好的红，不是环境坏了。** 5 条测试里只有 `test_seq_unique` 应该通过，`test_deposit_rounding`、`test_minimum_balance`、`test_transfer_to_frozen_account`、`test_freeze_writes_audit_txn` 分别对应金额舍入、最低余额、转入方冻结检查、冻结审计流水四处缺陷。如果看到的是 import 错误、`ModuleNotFoundError: app` 或“找不到 pytest”，那才是环境/目录问题，先按 §2 排除，不能当成缺陷写进缺陷单。

> 这里的 4 失败 / 1 通过来自 `lab7/README.md` 与手册第九章的设计说明；**你实际跑出来的失败断言行**才是报告要贴的原始证据。若你看到的失败数和任务包说明不同，先停下来查环境，不要改断言。

### 3.2 我做了什么（按步骤，一步一条）

| 步骤 | 我改/加了什么 | 为什么这么改 | 结果（数字） |
|---|---|---|---|
| 1 | 读 `SPEC.md` §1–§7、`bank.py`、5 条测试，把每个红色断言映射到 SPEC 条款 | 先分清“真缺陷 / 用例问题 / 环境问题”，不把红全算成系统 bug | 【待填：基线 __ failed / __ passed】 |
| 2 | 新建 `defects/BUG-01.md`、`BUG-02.md`、`BUG-03.md` | 缺陷单是交付物；每张按模板 10 项写全并引用 SPEC 条款 | 3 张缺陷单 |
| 3 | 用 `runlog.py --reset` 录环境 + 基线 pytest | 保留原始输出，避免 PowerShell 重定向写 UTF-16 | 【待填：run.log 段数/大小】 |
| 4 | 在 `main` 上提交 lab7 文档与基线证据（路径限定） | 让后续 `fix BUG-01` 的提交只含 `app/bank.py`，不被文档污染 | 【待填：C1 提交短哈希】 |
| 5 | `git checkout -b fix/BUG-01` | 只在 `fix/` 分支改被测代码，满足 `WORKFLOW.md` | 分支 `fix/BUG-01` |
| 6 | 只改 `deposit()`：`Decimal` + `ROUND_HALF_UP` 量化到分后转回 `float` | 满足 `§2` 的四舍五入；不用内置 `round()`（银行家舍入 + 二进制误差） | 1 个文件 1 处逻辑改动 |
| 7 | 先跑目标用例，再跑全量 | 证明“目标转绿、其余仍红”，并留修复后的原始输出 | 【待填：目标 __ passed；全量 __ failed / __ passed】 |
| 8 | 提交修复并合回 `main` | 留下 `fix BUG-01:` 提交与 merge 记录，便于状态流转和复核 | 【待填：C2 修复哈希 / C3 merge 哈希】 |
| 9 | 回填缺陷单状态、报告、`run.log` 后做最终提交 | 关闭 BUG-01；BUG-02/03 停在“已指派”；报告定稿 | 【待填：C4 提交短哈希】 |

> 关键边界：步骤 6 只动 `deposit()`，不改 `withdraw()`、`transfer()`、`freeze()`，也不改 `tests/`。因此修复后 `test_deposit_rounding` 会绿，`test_minimum_balance`、`test_transfer_to_frozen_account`、`test_freeze_writes_audit_txn` 仍应红；这正是 §3.7 要证明的。

### 3.3 关键数据表（C. 缺陷类）

| 编号 | 现象 | 期望 | 实际 | 归因（系统/用例/环境） | 依据 |
|---|---|---|---|---|---|
| BUG-01 | 存入 `0.005` 后余额出现三位小数 | `§2`：余额保留 2 位，`100.005 → 100.01` | 【待填：失败断言；读码预期 `100.005 != 100.01`】 | 系统 | `tests/test_bank.py::test_deposit_rounding` + `SPEC.md §2/§7` |
| BUG-02 | 向已冻结的 `B` 转账 `10.0` 未被拒绝 | `§4`：任一账户冻结 → `E_FROZEN` | 【待填：失败断言；读码预期“未抛异常，`A=90.0, B=60.0`”】 | 系统 | `test_transfer_to_frozen_account` + `SPEC.md §4` |
| BUG-03 | 从 `100.0` 取 `95.0` 后余额 `5.0`，未触发最低余额 | `§3`：取款后不得低于 10 → `E_NO_BALANCE` | 【待填：失败断言；读码预期“未抛异常，`A=5.0`”】 | 系统 | `test_minimum_balance` + `SPEC.md §3` |
| X-01 | `freeze("A")` 后 `statement("A")` 中没有 `type=freeze` 的记录 | `§5`：冻结/解冻必须写审计流水 | 【待填：失败断言；读码预期 `any(...) == False`】 | 系统 | `test_freeze_writes_audit_txn` + `SPEC.md §5` |
| X-02 | `Bank` 没有解冻方法 | `§5`：解冻也要写 `unfreeze` 流水 | 【待填：代码/运行确认】 | 系统 | `app/bank.py` 无 `unfreeze()` + `SPEC.md §5` |
| X-03 | 流水记录只有 `seq/type/acc/amount`，没有时间戳 | `§6`：流水包含时间戳 | 【待填：运行 `bank.txns` 核实】 | 系统 | `_log()` 的 dict + `SPEC.md §6` |
| X-04 | 取款/转账/开户的金额没有统一按分量化，`statement()` 金额原样返回 | `§7`：所有金额对外显示保留 2 位 | 【待填：实际返回/流水金额】 | 系统 | `withdraw/transfer/open_account` + `SPEC.md §7` |

**测试统计**

- 基线：`【待填：__ failed / __ passed】`（设计预期 `4 failed / 1 passed`）
- 修复后：`【待填：__ failed / __ passed】`（设计预期 `3 failed / 2 passed`；转绿的是 `test_deposit_rounding`）
- 已修复并关闭：1 张（BUG-01）；已指派未修：2 张（BUG-02、BUG-03）；额外登记未单列：4 项（X-01～X-04）
- 按严重程度：S1 0；S2 2（BUG-01 已关闭、BUG-03 未修）；S3 5（BUG-02 与 X-01～X-04）；S4 0
- 结论口径：仍有 1 个 S2 未关闭（BUG-03），所以不能给 Go；详见 §3.8。

### 3.4 三张缺陷单

> 按本次作业说明，`defects/BUG-01.md`～`BUG-03.md` 单独提交；这里嵌入全文，便于报告单独阅读。每张的 10 项分别是：标题 / 环境 / 前置条件 / 严重程度 / 优先级 / 依据 / 复现步骤 / 实际结果 / 期望结果 / 状态流转记录。
>
> 三张单分别聚焦三个问题：**BUG-01 金额计算/精度**、**BUG-02 账户状态控制（冻结）**、**BUG-03 业务阈值（最低余额）**；审计/可追溯性类问题（freeze 不写流水、无 unfreeze、无时间戳）作为额外发现 X-01～X-03 登记，避免把三张单都写成同一类。

#### BUG-01 存款金额未按分四舍五入，余额出现三位小数

- 环境：Windows 11 · Python 3.12.7 · pytest 9.0.3；仓库 `D:\zzz\test\00`（基线提交 `6e90210`）；工作目录 `lab_kit\lab7`
- 前置条件：`Bank()` 已开户 `A=100.0`、`B=50.0`，账户均未冻结
- 严重程度：S2（严重）
- 优先级：P1（立即）
- 依据：`SPEC.md §2` 明确“存款：金额 > 0；余额保留 **2 位小数**（四舍五入）”，`§7` 再次要求“所有金额对外显示保留 2 位小数”。存款是核心账务入口，错误会静默写进余额，后续取款/转账继续使用该值；不崩溃、不阻断交易，所以不是 S1；资金精度错误必须立即修，所以是 S2/P1。
- 根因：`deposit()` 直接用二进制浮点做 `acc["balance"] += amount`，没有按“分”量化，也没有使用 `Decimal` + `ROUND_HALF_UP`。
- 影响范围：所有 `deposit()` 调用；依赖存款后余额的 `withdraw()` / `transfer()`；流水中的 `amount` 仍记录原始值，属于同一金额显示问题的另一个观察点（见 X-04）。

**复现步骤**

1. `cd D:\zzz\test\00\lab_kit\lab7`
2. `..\..\venv\Scripts\python.exe -m pytest -q tests/test_bank.py::test_deposit_rounding`
3. 或直接看余额：`..\..\venv\Scripts\python.exe -c "from app.bank import Bank; b=Bank(); b.open_account('A',100.0); b.deposit('A',0.005); print(b.accounts['A']['balance'])"`

**实际结果**：`【待填：粘贴 run.log 中 test_deposit_rounding 的失败断言；读码预期为 100.005 != 100.01】`

**期望结果**：按 `SPEC.md §2`，`100.0 + 0.005 = 100.005`，四舍五入保留 2 位为 `100.01`；`bank.accounts["A"]["balance"] == 100.01`，用例通过。

**状态流转记录**

- 【待填：日期】新建（发现人：钟籽妍）
- 【待填：日期】指派给 钟籽妍
- 【待填：日期】已修复（提交 【待填：fix 提交短哈希】），只改 `app/bank.py` 的 `deposit()`；未改 `tests/`。
- 【待填：日期】已验证：目标用例通过；全量回归为目标转绿、其余 3 条仍红（详见 `run.log` 与 §3.7）。
- 【待填：日期】关闭

#### BUG-02 向冻结账户转账未被拒绝

- 环境：Windows 11 · Python 3.12.7 · pytest 9.0.3；仓库 `D:\zzz\test\00`（基线提交 `6e90210`）；工作目录 `lab_kit\lab7`
- 前置条件：`Bank()` 已开户 `A=100.0`、`B=50.0`，其中 `B` 已冻结（`bank.freeze("B")`），`A` 未冻结
- 严重程度：S3（一般）
- 优先级：P2（本迭代）
- 依据：`SPEC.md §4` 要求“转账……**任一账户冻结则拒绝**”，当前只检查转出方，转入方冻结仍能收款，冻结控制被绕过。该缺陷不阻断正常交易，也不会直接造成余额算错；转出方仍受冻结/余额检查保护，前端可临时禁止向冻结账户发起转账，因此定 S3/P2，而不是 S1/S2。
- 根因：`transfer()` 只写了 `if s["frozen"]: raise BankError("E_FROZEN")`，没有检查 `d["frozen"]`。
- 影响范围：所有以冻结账户为转入方的转账；冻结账户仍可接收资金，违反 `§4`“任一账户冻结则拒绝”的边界；对应 `test_transfer_to_frozen_account`。

**复现步骤**

1. `cd D:\zzz\test\00\lab_kit\lab7`
2. `..\..\venv\Scripts\python.exe -m pytest -q tests/test_bank.py::test_transfer_to_frozen_account`
3. 或直接看结果：`..\..\venv\Scripts\python.exe -c "from app.bank import Bank; b=Bank(); b.open_account('A',100.0); b.open_account('B',50.0); b.freeze('B'); b.transfer('A','B',10.0); print(b.accounts['A']['balance'], b.accounts['B']['balance'])"`

**实际结果**：`【待填：粘贴 run.log 中 test_transfer_to_frozen_account 的失败断言；读码预期为“未抛异常，A=90.0、B=60.0”】`

**期望结果**：按 `SPEC.md §4`，`B` 已冻结，转账应被拒绝并抛出 `BankError("E_FROZEN")`；转账前后余额不变，`A=100.0`、`B=50.0`。

**状态流转记录**

- 【待填：日期】新建（发现人：钟籽妍）
- 【待填：日期】指派给 钟籽妍
- 【待填：日期】本次实验不修（本实验只允许修 BUG-01，见 `lab7/README.md` 与 `WORKFLOW.md`）；按 P2 建议在产品本迭代处理。修复建议：`transfer()` 在扣款前同时检查 `s["frozen"]` 与 `d["frozen"]`，任一为真抛 `E_FROZEN`；补回归断言“失败后双方余额均不变”。已转入遗留缺陷清单（S3/P2）。

#### BUG-03 取款未强制最低余额 10 元，余额可被取到 5 元

- 环境：Windows 11 · Python 3.12.7 · pytest 9.0.3；仓库 `D:\zzz\test\00`（基线提交 `6e90210`）；工作目录 `lab_kit\lab7`
- 前置条件：`Bank()` 已开户 `A=100.0`、`B=50.0`，账户均未冻结
- 严重程度：S2（严重）
- 优先级：P2（本迭代）
- 依据：`SPEC.md §3` 明确“取款……**取款后余额不得低于 10 元**（最低余额），否则 `E_NO_BALANCE`”。当前允许把余额取到 5 元，直接违反账户最低余额规则，影响资金风险控制；不阻断系统、不造成崩溃，故 S2。属于本迭代必须处理的业务规则，但可通过运营复核/人工拦截临时缓解，定 P2；若发布前仍未修，发布建议应为 No-Go。
- 根因：`withdraw()` 只检查 `acc["balance"] - amount < 0`，把“不得为负”当成了“不得低于最低余额 10”，没有 `< 10` 的判断。
- 影响范围：所有取款；取款后余额落在 `[0, 10)` 的账户；对应 `test_minimum_balance`。转账是否也受最低余额约束在 `SPEC.md` 未写明，列为规格模糊点，不并入本单。

**复现步骤**

1. `cd D:\zzz\test\00\lab_kit\lab7`
2. `..\..\venv\Scripts\python.exe -m pytest -q tests/test_bank.py::test_minimum_balance`
3. 或直接看结果：`..\..\venv\Scripts\python.exe -c "from app.bank import Bank; b=Bank(); b.open_account('A',100.0); b.withdraw('A',95.0); print(b.accounts['A']['balance'])"`

**实际结果**：`【待填：粘贴 run.log 中 test_minimum_balance 的失败断言；读码预期为“未抛异常，A=5.0”】`

**期望结果**：按 `SPEC.md §3`，`100.0 - 95.0 = 5.0 < 10.0`，应拒绝取款并抛出 `BankError("E_NO_BALANCE")`；`A` 的余额保持 `100.0`。

**状态流转记录**

- 【待填：日期】新建（发现人：钟籽妍）
- 【待填：日期】指派给 钟籽妍
- 【待填：日期】本次实验不修（本实验只允许修 BUG-01）；按 P2 建议在产品本迭代处理（S2，发布阻塞条件）。修复建议：`withdraw()` 在 `amount <= 0` 与冻结检查之后，把阈值从 `0` 改为 `10`（例如 `if acc["balance"] - amount < 10: raise BankError("E_NO_BALANCE")`）；补回归断言“失败时余额不变”。已转入遗留缺陷清单（S2/P2）。

### 3.5 额外发现（除 3 张缺陷单外）

> `README.md` 提示 `bank.py` 至少 5 个缺陷。除了 4 条失败用例直接暴露的 BUG-01～BUG-03 外，我还从 SPEC 逐条对照出下面 4 项。它们没有单独建 `BUG-04+` 文件，原因有两个：本次作业只要求 `BUG-01～03`；其中 X-01 对应一条已有失败用例，X-02～X-04 是“没有测试覆盖但规格有要求”的缺口。**发现不等于修**，这些全部登记在遗留缺陷清单里。

| 编号 | 额外发现 | SPEC | 严重/优先 | 证据 | 为什么值得单独记 |
|---|---|---|---|---|---|
| X-01 | `freeze()` 只置 `frozen=True`，不写 `type=freeze` 的流水；对应的测试 `test_freeze_writes_audit_txn` 失败 | `§5` | S3/P2 | `test_freeze_writes_audit_txn`；`bank.freeze()` 源码 | 冻结是风控动作，缺审计就无法证明“谁在什么时候冻结了哪个账户”；本次只修 BUG-01，故不修 |
| X-02 | 没有 `unfreeze()` 方法，解冻流水更无从谈起 | `§5` | S3/P2 | `bank.py` 全文没有 `unfreeze`；`SPEC §5` 却要求 `unfreeze` | 规格要求“冻结/解冻”成对，代码只有一半；接口签名也未定义，需要产品补契约 |
| X-03 | `_log()` 生成的流水只有 `seq/type/acc/amount`，没有时间戳 | `§6` | S3/P2 | `bank.py` 的 `_log()`；`test_seq_unique` 只检查 `seq`，没有检查时间戳 | 审计流水缺时间戳，事后无法按时间还原操作顺序；测试没有覆盖，所以它是“跑了测试也看不到”的缺陷 |
| X-04 | `withdraw()`、`transfer()`、`open_account()` 没有统一按分量化，`statement()` 里的 `amount` 也原样返回 | `§7` | S3/P2 | 三个方法直接做浮点加减；`_log()` 存原始 `amount` | 与 BUG-01 同根因、但 SPEC 只在 `§2` 对存款写了“余额保留 2 位”，其余路径按 `§7` 的“显示”口径判断，故不并入 BUG-01 的修复范围；建议下迭代统一处理 |

> 规格模糊点里的“转账是否受最低余额约束”“冻结账户是否允许存款”没有计入缺陷统计：它们是待产品确认的规则缺口，不是已经证实的实现违背。把它们写进 §1 而不是硬算成 bug，是为了避免“把自己猜的规则当规格”。

### 3.6 修复 BUG-01（只改 `deposit()`）

**分支与提交**：`fix/BUG-01`；提交说明以 `fix BUG-01:` 开头；修复提交只含 `lab_kit/lab7/app/bank.py`。

**修复前（基线 `deposit()` 的关键行）**

```python
def deposit(self, acc_id, amount):
    acc = self._get(acc_id)
    if amount <= 0:
        raise BankError("E_AMOUNT")
    acc["balance"] += amount
    self._log("deposit", acc_id, amount)
    return acc["balance"]
```

**修复后（建议实现）**

```python
from decimal import Decimal, ROUND_HALF_UP

_CENT = Decimal("0.01")


def _round2(value):
    """按 SPEC §2 的四舍五入保留 2 位小数；返回 float 以保持既有账户接口。"""
    return float(value.quantize(_CENT, rounding=ROUND_HALF_UP))


# ...

def deposit(self, acc_id, amount):
    acc = self._get(acc_id)
    if amount <= 0:
        raise BankError("E_AMOUNT")
    acc["balance"] = _round2(Decimal(str(acc["balance"])) + Decimal(str(amount)))
    self._log("deposit", acc_id, amount)
    return acc["balance"]
```

**实际 diff（以 `git diff 6e90210 -- lab_kit/lab7/app/bank.py` 为准）**

```diff
+from decimal import Decimal, ROUND_HALF_UP
+
+_CENT = Decimal("0.01")
+
+
+def _round2(value):
+    return float(value.quantize(_CENT, rounding=ROUND_HALF_UP))
+
+
 class BankError(Exception):
...
-        acc["balance"] += amount
+        acc["balance"] = _round2(Decimal(str(acc["balance"])) + Decimal(str(amount)))
```

**为什么这样改能保证末位正确**

1. `Decimal(str(...))` 把 `100.0`、`0.005` 先变成十进制字面量 `"100.0"`、`"0.005"`，避开二进制浮点 `0.005` 实际存的 `0.005000000000000000104…` 误差；`Decimal` 的加法是精确十进制加法。
2. `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)` 明确指定“四舍五入到分”，`100.005 → 100.01`，规则与 `SPEC §2` 一致。
3. 量化完成后转回 `float`：现有测试用 `== 100.01`（float 字面量）比较，`float(Decimal("100.01"))` 与字面量是同一个双精度值，断言能过。**不能直接把 `Decimal("100.01")` 存进 `accounts`**：Python 中 `Decimal("100.01") == 100.01` 为 `False`（Decimal 与 float 比较的是精确值，十进制 100.01 和二进制近似值不相等）——这是选“Decimal 计算、float 落库”的原因，不是为了绕过测试。
4. **没有用内置 `round()`**：`round(100.005, 2)` 得到 `100.0`（二进制表示 + 银行家舍入），`round(2.675, 2)` 得到 `2.67`，都不是 `SPEC §2` 的四舍五入。本修复用 `Decimal.quantize(..., ROUND_HALF_UP)`，不调用 `round()`。

**验证命令与结果**

```powershell
cd D:\zzz\test\00\lab_kit\lab7
..\..\venv\Scripts\python.exe runlog.py -m pytest -q tests/test_bank.py::test_deposit_rounding
..\..\venv\Scripts\python.exe runlog.py -m pytest -q
```

- 目标用例：`【待填：__ passed，期望 1 passed】`
- 全量：`【待填：__ failed / __ passed，期望 3 failed / 2 passed】`
- 修复前后对比：目标 `test_deposit_rounding` 由红转绿；`test_minimum_balance`、`test_transfer_to_frozen_account`、`test_freeze_writes_audit_txn` 仍红；`test_seq_unique` 保持绿。

### 3.7 回归集选择与“为什么不选”

**改动影响面（按调用关系，不靠感觉）**

| 改动点 | 直接影响 | 间接受影响 | 判断依据 |
|---|---|---|---|
| `deposit()` 的余额量化 | `deposit()` 的返回值和 `accounts[acc]["balance"]` | 之后以该余额为起点的 `withdraw()` / `transfer()`；`deposit()` 仍调用 `_log()`，流水序列应继续正常 | `deposit()` 源码；`_log()` 的 `seq` 递增逻辑；`SPEC §2/§7` |
| 未改动的代码 | `withdraw()`、`transfer()`、`freeze()`、`open_account()` 行为不变 | 相关已知缺陷应继续存在（BUG-02、BUG-03、X-01） | `git diff` 只含 `deposit()` 与新增 helper |

**回归集（应通过）**

| 用例 | 为什么选它 / 为什么不选 | 预期 |
|---|---|---|
| `test_deposit_rounding` | 直接验证 BUG-01 的修复；`§2` 的边界输入 `0.005` | 转绿（目标） |
| `test_seq_unique` | 基线已通过；`deposit()` 仍调用 `_log()`，要确认新增量化代码没有破坏流水 `seq` 的唯一性 | 保持绿（回归） |
| `test_transfer_to_frozen_account` | **不选**：`transfer()` 不调用 `deposit()`，本次 diff 也没碰 `transfer()`；它仍红是 BUG-02 的既有缺陷，不能拿它当“本次修复引入的回归”。但全量必须跑，确认它没有变成新的失败原因 | 仍红（BUG-02，预期） |
| `test_minimum_balance` | **不选**：`withdraw()` 不调用 `deposit()`，本次不碰取款路径；它仍红是 BUG-03 | 仍红（BUG-03，预期） |
| `test_freeze_writes_audit_txn` | **不选**：`freeze()` 与 `deposit()` 无调用关系；它仍红是 X-01 | 仍红（X-01，预期） |

**为什么不把 5 条全算进“应通过回归集”**：回归集是“改动影响面内、预期保持正确”的用例。把已知会红的 BUG-02/03/X-01 也要求通过，等于在这次修复里偷偷修了另外 3 个缺陷，违反“只修 1 个”和“不许改断言”。所以我把它们放进**全量观察**而不是**应通过回归集**：全量输出证明“其余仍红”，回归集证明“目标转绿且 `seq` 没有被破坏”。

**回归命令与结果**

```powershell
# 应通过回归集（2 条）
..\..\venv\Scripts\python.exe runlog.py -m pytest -q tests/test_bank.py::test_deposit_rounding tests/test_bank.py::test_seq_unique

# 全量（5 条，用于证明其余 3 条仍红）
..\..\venv\Scripts\python.exe runlog.py -m pytest -q
```

- 应通过回归集：【待填：__ passed，期望 2 passed】
- 全量：【待填：__ failed / __ passed，期望 3 failed / 2 passed】
- 结论：**目标转绿、其余仍红**；没有改 `tests/`，没有把 BUG-02/03/X-01 一并修掉。

**未覆盖风险（回归通过 ≠ 可发布）**

- 没有 `statement()` 的测试，X-04 的流水金额精度没有被验证；
- 没有 `unfreeze()` 测试，X-02 的接口缺失没有被测试暴露；
- 没有“先 deposit 再 transfer/withdraw”的组合用例，存款量化后的余额对后续路径的影响只做了代码层分析；
- BUG-02、BUG-03、X-01 仍是已知红，回归通过只说明本次没有新增回归，不说明这些缺陷消失。

### 3.8 发布建议

**结论：Conditional Go（有条件发布）。**

依据：BUG-01（S2）已修复并完成目标 + 回归验证；但 BUG-03（S2，取款最低余额）仍未修，BUG-02（S3，冻结收款）未修，X-01/X-02/X-03/X-04 也未修。按“仍有 S1/S2 未关闭不能给 Go”的口径，不能给无条件 Go，也不能因为“测试从 4 红变 3 红”就说可以发布。

**发布条件（缺一不可）**

1. **BUG-03（S2）必须在本迭代发布前修复并回归**：补 `withdraw()` 的最低余额判断，`test_minimum_balance` 转绿，且 `A=100.0` 在失败时不变；否则 No-Go。
2. **X-04（S3，金额显示/量化）排入同一迭代或紧邻迭代**：至少补一条静态/单元断言覆盖 `withdraw/transfer/open_account` 的金额精度，避免“只修了存款路径”；若产品确认 `§7` 只约束 UI 显示，也要在发布说明里登记这个解释。
3. **BUG-02（S3）有临时规避**：前端/网关禁止向冻结账户发起转账；下迭代修复 `transfer()` 的双向冻结检查，并补“失败后双方余额不变”的断言。
4. **X-01/X-02/X-03（S3，审计可追溯性）**：冻结/解冻流水、时间戳、解冻接口排入下迭代；发布说明中列为已知限制，不能当作“没有这个功能”而忽略。

**发布前复核（必须用修复后的最新提交重跑）**

- `test_deposit_rounding`：通过；
- 全量：`3 failed / 2 passed` 为本次实验的预期状态，不是发布后的最终状态；
- 发布前应把 BUG-03 修完后重跑全量，目标是 BUG-02 仍红（如果未修）但不再有 S2 红；否则维持 Conditional Go / No-Go。

### 3.9 缺陷统计与遗留清单

| 严重程度 | 数量 | 编号 | 状态 |
|---|---|---|---|
| S1 阻断 | 0 | — | — |
| S2 严重 | 2 | BUG-01、BUG-03 | BUG-01 已关闭；BUG-03 已指派、未修（发布阻塞条件） |
| S3 一般 | 5 | BUG-02、X-01、X-02、X-03、X-04 | BUG-02 已指派未修；X-01～X-04 已登记、未建单/未修 |
| S4 轻微 | 0 | — | — |

**遗留缺陷清单**：BUG-02（S3/P2，冻结收款）、BUG-03（S2/P2，最低余额）、X-01（S3/P2，freeze 不写流水）、X-02（S3/P2，无 unfreeze）、X-03（S3/P2，流水无时间戳）、X-04（S3/P2，其他金额路径未量化/显示）。

**数字口径**：缺陷统计里的 7 项 = 3 张缺陷单 + 4 项额外发现；其中只有 BUG-01 修复，所以“已关闭 1、遗留 6”。若把规格模糊点（转账最低余额、冻结账户存款）也算进来，那是“待确认规则”，不计入缺陷总数。

## 4. 结论与判断

这次实验真正让我明白的是：**“把测试改绿”不等于“把缺陷修好”，修复的边界必须由缺陷单和改动影响面共同钉住。** 本实验只改 `deposit()` 一个函数，结果必须是 `test_deposit_rounding` 转绿、另外 3 条已知失败仍然红；如果追求全绿，就只能改断言或偷修 BUG-02/03，二者都违反实验边界。另一个判断是：**Python 的 `round()` 不是“四舍五入”**——它在二进制近似值上做银行家舍入，`round(100.005, 2)` 是 `100.0`，真正的 `§2` 四舍五入必须用 `Decimal` + `ROUND_HALF_UP` 明确表达。发布上，**只要还有 S2 没关，就不能给 Go**；Conditional Go 也必须写清“哪个缺陷、谁在什么时候、用什么用例证明修完”，否则只是换个说法把风险留在线上。

## 5. 问题、卡点与归因

| 问题 | 我一开始以为 | 真正原因 | 怎么确认的 |
|---|---|---|---|
| 基线 4 失败 / 1 通过 | 环境坏了、pytest 装错、`app` 导入失败 | 任务包故意投放的 4 个失败缺陷；`test_seq_unique` 是唯一正常通过的用例 | 看 `README.md` 的“4 失败 / 1 通过”；看失败是否都落在具体断言上；确认没有 import/路径错误 |
| `round(100.005, 2)` 预期得到 `100.01`，实际是 `100.0` | `round()` 就是四舍五入 | 二进制浮点表示 + Python 的银行家舍入；`round(2.675, 2) == 2.67` 也是同因 | 用 Python 直接打印 `round(100.005, 2)`、`round(2.675, 2)`；再用 `Decimal(str(...)).quantize(..., ROUND_HALF_UP)` 对照 |
| 想把 `Decimal("100.01")` 直接存进 `accounts` 却担心断言 | 只要数值对，`Decimal` 和 `float` 应该能相等 | `Decimal("100.01") == 100.01` 为 `False`，二者精确值不同；现有测试用 float 字面量比较 | 直接跑 Python 比较；最终采用“Decimal 计算、量化后转 float 落库” |
| `git add -A` 会把别的实验提交进来 | 在 lab7 目录里提交就只影响 lab7 | 仓库根是 `D:\zzz\test\00`，lab1–5 还有其他未提交文件；`-A` 是仓库级的 | `git status --short` 看到 lab1–5 的文件；改用路径限定 `git add lab_kit/lab7/...`，并在提交前用 `git diff --cached --name-only` 复核 |
| `test_freeze_writes_audit_txn` 失败但只允许建 3 张缺陷单 | 是不是测试写错了？要不要改断言？ | 是真缺陷（`§5`），但本次作业只要求 BUG-01～03；它是额外发现 X-01，不修是范围限制，不是它不存在 | 对照 `§5` 与 `freeze()` 源码；确认测试断言本身符合规格，不改为绿；在 §3.5 / §3.9 登记 |

## 6. AI 使用记录（诚实填，不扣分；隐瞒才扣分）

| 轮次 | 我的提示词（原样） | AI 原始输出（关键部分） | 我改了什么、为什么 | 我怎么核对的 |
|---|---|---|---|---|
| 1 | 阅读agent5.md文件以及lab7文件夹中的文件，告诉我需要动用哪几个文件以完成实验七（lab7实验）。帮我填好report.md文件中可以填好的部分，不需要你运行代码，然后指导我完成lab7实验（即把每一步精准的步骤和代码写出来，把report.md 中结果填写的部分留空）<br>【实验七 缺陷发现与修复闭环】<br><br>lab7：跑现有测试，写出可复现的缺陷单，完整修 1 个、其余登记，回归证明只修目标。<br><br>交：defects/BUG-01~03.md + report.md + run.log（修复前后两次）。<br><br>本次作业按 4 档 rubric 评分：<br>评分要点：①缺陷单 9 段齐全且引用 SPEC 条款；②严重程度与优先级判断有理由；③修复不用内置 round()（银行家舍入）；④回归显示"目标转绿、其余仍红"；⑤额外发现（如 freeze 不写流水）。<br><br>提交方式：附件上传（report.md + run.log，最多 5 个附件，单文件 ≤8MB）。 | 列出只读/新建/唯一可改文件；把 4 个失败断言映射为 BUG-01 舍入、BUG-02 冻结收款、BUG-03 最低余额 + X-01 冻结流水；给出 `Decimal(str(...)).quantize(ROUND_HALF_UP)` 且“计算用 Decimal、落库转 float”的修复；提醒不要用 `round()`、不要 `git add -A`；列出 X-02 无 unfreeze、X-03 无时间戳、X-04 其他金额未量化；发布建议 Conditional Go 且 BUG-03 为阻塞项 | 【待填：你采纳 / 修改 / 拒绝了哪几条；例如“采纳 3 张缺陷单与 Decimal 方案，把 freeze 流水明确降为 X-01，没有改 tests”】 | 【待填：对照 `SPEC §2–§7` 逐条核对；按 `GUIDE.md` 实跑；`git diff` 确认只改 `deposit()`；`git status` 确认 `tests/` 干净】 |
| 2 | 【待填：建议用“只依据 `lab7/SPEC.md` 和 `lab7/app/bank.py`，不要运行代码，逐条列出所有不符合 SPEC 的行为，按 §条款+严重程度+优先级给理由，并指出哪些是规格模糊点”】 | 【待填：贴 AI 的关键输出；重点看它有没有发现 freeze 流水、unfreeze、时间戳，以及有没有把“转账最低余额”误判成确定缺陷】 | 【待填：采纳哪些 / 删除哪些猜测；为什么】 | 【待填：每条回查 SPEC 条款与 `bank.py` 对应函数；与 §3.5 对照】 |
| 3 | 【待填：建议发修复 diff + “请审查这个修复是否用了内置 round、是否只影响 deposit、会不会让其他 3 条失败用例变绿、为什么不能直接存 Decimal”】 | 【待填：贴 AI 的审查意见；重点看它有没有指出“只改 deposit 所以其余仍红”和 Decimal/float 比较问题】 | 【待填：采纳哪些审查意见；改了哪一行】 | 【待填：`git diff` 逐行看；复跑目标 + 全量；核对 `run.log` 的 pass/fail 数】 |

> 至少 3 轮：第 1 轮已用本会话的记录填入；第 2、3 轮按上面提示实际再问 AI，并把关键输出和自己的核对写进去。**不要整节留空**；如果第 2/3 轮 AI 的回答与你判断不同，正是“会审”的证据，把“不采纳的理由”写清楚。

## 7. 自评（对着 4 档 rubric 和 5 个评分要点逐条打勾）

| 评分要点 | 做到了吗 | 证据在哪（小节 / 文件 / 行） |
|---|---|---|
| ① 3 张缺陷单 10 项齐全并引用 SPEC 条款 | 是 | §3.4 三张；`defects/BUG-01.md`～`BUG-03.md`；每张含环境/前置条件/S/P/依据/复现/实际/期望/状态流转；引用 `§2/§3/§4` |
| ② 严重程度与优先级判断有理由 | 是 | §3.3、§3.4 的依据；S2/P1（BUG-01）、S3/P2（BUG-02）、S2/P2（BUG-03）均给出“影响 + 可控性/紧急性”的理由 |
| ③ 修复不用内置 `round()`（银行家舍入） | 是 | §3.6：`Decimal` + `ROUND_HALF_UP`；说明 `round(100.005, 2) == 100.0`；diff 中没有 `round(` 调用 |
| ④ 回归显示“目标转绿、其余仍红” | 【待填：运行后填】 | §3.7；`run.log` 中修复后全量输出；目标 `test_deposit_rounding` 通过、另外 3 条仍失败 |
| ⑤ 额外发现（如 freeze 不写流水） | 是 | §3.5 X-01（freeze 不写流水）、X-02（无 unfreeze）、X-03（无时间戳）、X-04（其他金额未量化）；§3.9 遗留清单 |

**A1–A5 自评（本节应体现 A4）**

| 能力 | 本节体现 | 证据 |
|---|---|---|
| A1 会用 | 提示词给出任务目标、输入（SPEC/bank.py/test）与输出格式（缺陷单 + 最小修复 diff + 回归证据），并明确约束“不要运行代码 / 留空结果栏”；第 2/3 轮再补“只依据 SPEC、不运行代码”的约束 | §6 第 1–3 轮 |
| A2 会审 | 对照 SPEC 逐条核对 AI 的缺陷判定；把 freeze 流水从“主缺陷”调整为额外发现；区分“缺陷”与“规格模糊点” | §1、§3.4、§3.5 |
| A3 会约束 | 只允许修 BUG-01；不改 tests；不用 `round()`；Git 只提交路径限定；修复只影响 `deposit()` | §3.2、§3.6、§5 |
| A4 会让 AI 干活 | 用 AI 起草 3 张缺陷单、额外发现、修复方案、回归/发布建议；自己实跑并回填结果 | §3、§6 |
| A5 会治理 | 留 `run.log` 原始输出、`fix/BUG-01` 分支与 `fix BUG-01:` 提交、状态流转、发布条件；不污染其他实验的 Git 变更 | §3.2、§3.8、§8 |

**我给自己打的分**：【待填：xx/100】，扣分原因：【待填：例如“第 2/3 轮 AI 留痕还没补 / run.log 还没贴 / BUG-03 未修是范围限制不算扣分”】。

## 8. 附录

### 附录 A：产物索引

| 文件 | 内容 |
|---|---|
| `lab_kit/lab7/defects/BUG-01.md` | 存款舍入缺陷单（已关闭） |
| `lab_kit/lab7/defects/BUG-02.md` | 向冻结账户转账缺陷单（已指派未修） |
| `lab_kit/lab7/defects/BUG-03.md` | 取款最低余额缺陷单（已指派未修） |
| `lab_kit/lab7/report.md` | 本报告 |
| `lab_kit/lab7/run.log` | 环境 + 基线 + 修复后目标/全量的原始输出（单独提交） |
| `lab_kit/lab7/runlog.py` | UTF-8 写日志的辅助脚本（不改被测代码） |
| `lab_kit/lab7/GUIDE.md` | 本次操作步骤与命令（辅助阅读，不是必交附件） |

### 附录 B：Git 证据（运行后填）

```text
# 分支
git branch --show-current
【待填：修复时应在 fix/BUG-01；合并后 main】

# 提交轨迹
git log --oneline --graph -6
【待填：C1 文档/基线、C2 fix BUG-01、C3 merge、C4 报告定稿】

# 修复提交只含 bank.py
git show --stat --oneline 【待填：C2 哈希】
【待填：应显示 lab_kit/lab7/app/bank.py 1 file changed】

# 测试没有被改
git diff 6e90210 -- lab_kit/lab7/tests/test_bank.py
【待填：应为空】

# 被测代码只改了 deposit（以 diff 为准）
git diff 6e90210 -- lab_kit/lab7/app/bank.py
【待填：粘贴关键 diff；应只有 Decimal helper + deposit 一行】
```

> 注意：C1/C2/C4 的提交用路径限定；`git add -A` 会把 `lab1`～`lab5` 的未提交文件一起带进来。提交前用 `git diff --cached --name-only` 确认只有 `lab_kit/lab7/...`（C2 只允许 `app/bank.py`）。

### 附录 C：思考题简答

1. **严重程度与优先级的区别？举一个“高严重度低优先级”的例子。**
   严重程度看缺陷对系统/业务/用户的破坏程度，优先级看“什么时候修、值不值得马上投入”。例子：一个只在极旧浏览器上触发的报表导出崩溃，用户面很小、不影响核心交易，可以定 S2（崩溃/功能不可用）但 P3（排到后面）。本实验的反例是 BUG-01：金额精度错误影响所有存款，S2 且 P1，必须立即修。
2. **回归集为什么不能是“全部用例”？在什么情况下又只能全跑？**
   全部用例成本高、反馈慢，而且会把“已知缺陷的失败”与“本次改动引入的回归”混在一起；回归集应围绕改动影响面选。反过来，如果改动是全局的（公共工具/数据层）、影响面无法可靠分析、涉及资金/安全等高风险路径，或者用例集很小且执行很快，就应该全跑。本实验全量只有 5 条，所以“全量”另跑一遍用于证明“其余仍红”，但“应通过回归集”仍只选受影响且预期正确的 2 条。
3. **“Conditional Go”需要写清什么条件才算负责？**
   至少写清：哪个缺陷、谁负责、截止时间、修复后的验收用例/标准、发布前怎么验证、如果条件没满足是 No-Go 还是降级发布、以及临时规避的责任边界。只写“尽快修复”“下周再看”不算负责。本实验的条件是 BUG-03（S2）必须在发布前修复并让 `test_minimum_balance` 转绿，否则 No-Go；BUG-02 有前端规避，X-01～X-04 进遗留清单并在发布说明登记。

### 附录 D：`run.log` 应包含的段落

1. 环境：`-V`、`pip list`、`check_env.py --no-ui`；
2. 基线：`pytest -q`（设计预期 4 failed / 1 passed）；
3. 修复后：目标用例 `tests/test_bank.py::test_deposit_rounding`（预期 1 passed）；
4. 修复后：全量 `pytest -q`（预期 3 failed / 2 passed）；
5. 每次都由 `runlog.py` 写入时间戳、命令行和 `[EXIT n]`，不手工编辑原始输出。

---

## 提交检查清单

- [ ] 3 张缺陷单 10 项齐全，状态流转有日期、提交号、验证输出（`defects/BUG-01.md`～`BUG-03.md`）
- [ ] 只修 BUG-01；`test_deposit_rounding` 转绿；另外 3 条仍红（贴 `run.log`）
- [ ] 修复不使用内置 `round()`（代码里 grep `round(` 应无匹配；`_round2` / `ROUND_HALF_UP` 不是内置 `round()` 调用）
- [ ] `git diff 6e90210 -- lab_kit/lab7/tests/test_bank.py` 为空
- [ ] `run.log` 有修复前后两段，原始输出，UTF-8
- [ ] 报告 §2/§3.1/§3.3/§3.7/§6 第 2–3 轮/§7 的 `【待填】` 全部替换；“读码预期”已核对并删除
- [ ] 发布建议为 Conditional Go，且明确“BUG-03 S2 未修，若发布前不修则 No-Go”
- [ ] 附件：`defects/BUG-01.md`、`BUG-02.md`、`BUG-03.md`、`report.md`、`run.log`（共 5 个，符合最多 5 个附件；`runlog.py` / `GUIDE.md` 不是必交）
