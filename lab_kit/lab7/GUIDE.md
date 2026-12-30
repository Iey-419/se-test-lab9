# lab7 操作指南（照做即可）

> 目标：把实验七一次做对——3 张可复现缺陷单、只修 BUG-01、修复前后两次原始输出、回归“目标转绿、其余仍红”、Conditional Go 发布建议。
>
> 本指南里的“预期输出”只用于自查；**报告和缺陷单里的最终数字必须来自你自己的 `run.log`**。
>
> 重要：本工作区是仓库根 `D:\zzz\test\00`，lab1–5 还有未提交文件。**禁止 `git add -A`**，否则会把其他实验混进 `fix BUG-01` 的提交。所有提交都用路径限定。

## 0. 本次要动的文件

**只读，不要改**

| 文件 | 用途 |
|---|---|
| `SPEC.md` | 唯一规格（§1–§7） |
| `app/bank.py` | 被测 `Bank`；唯一例外：在 `fix/BUG-01` 分支只改 `deposit()` |
| `tests/test_bank.py` | 5 条自带测试；**断言一条都不许改** |
| `pytest.ini` | `pythonpath = .`、`addopts = -q`；不改 |
| `README.md` / `WORKFLOW.md` | 任务边界与缺陷状态流转规则 |
| `defects/BUG-01.template.md` | 缺陷单模板（只作为格式依据） |
| `report_template.md` | 报告模板（只作为格式依据） |
| `requirements.txt`、`实验指导手册_V4.2.md` 第九章、`领取与提交说明.md` | 环境与评分口径 |
| `venv\`、`lab_kit\check_env.py` | 解释器与环境自检 |

**本次新建/产出的文件**

| 文件 | 状态 | 说明 |
|---|---|---|
| `defects/BUG-01.md` | 已写好 | 存款舍入；本次唯一修复并关闭 |
| `defects/BUG-02.md` | 已写好 | 向冻结账户转账；只到“已指派” |
| `defects/BUG-03.md` | 已写好 | 取款最低余额；只到“已指派” |
| `report.md` | 已写好骨架 | 可预填部分已填；`【待填】` 等实跑结果 |
| `runlog.py` | 已写好 | 把命令输出以 UTF-8 写入 `run.log` |
| `run.log` | 运行后生成 | 环境 + 基线 + 修复后目标/全量，原始输出 |
| `GUIDE.md` | 本文件 | 操作指南，不必作为附件提交 |

> 结论：**真正要提交的只有 5 个文件**：`defects/BUG-01.md`、`BUG-02.md`、`BUG-03.md`、`report.md`、`run.log`。正好符合“最多 5 个附件”。
> `app/bank.py` 的改动通过 Git 提交/分支留痕；不要把整份 `bank.py` 当附件交，老师看 diff。

## 1. 进入目录，确认起点

```powershell
cd D:\zzz\test\00
git status --short
git branch --show-current
git log --oneline -3
cd lab_kit\lab7
..\..\venv\Scripts\python.exe -V
```

自查：

- 当前应在 `main`；最近提交应为 `6e90210 init: 实验包基线`（或你之前提交的 lab7 文档）。
- `git status --short` 里可能有一堆 lab1–5 的 `??` / `M`，**不要管它们，也不要提交它们**。
- `git status --short lab_kit/lab7/app/bank.py` 应该为空；如果已有改动，先确认是不是你自己改的，必要时 `git restore lab_kit/lab7/app/bank.py` 回到基线。
- `-V` 最后一行应为 `Python 3.12.x`（实际以你机器为准）。

如果还没有 `fix/BUG-01` 分支，后面再建；如果之前建过，先确认没有未提交改动：

```powershell
git branch -a
git status --short lab_kit/lab7
```

## 2. 录基线和环境（动手修之前）

**第 1 条 `--reset` 会清空旧 `run.log`，只在开头用一次。**

```powershell
cd D:\zzz\test\00\lab_kit\lab7

# 2.1 环境（写进 run.log，方便报告引用）
..\..\venv\Scripts\python.exe runlog.py --reset -V
..\..\venv\Scripts\python.exe runlog.py -m pip list
..\..\venv\Scripts\python.exe runlog.py ..\check_env.py --no-ui

# 2.2 基线：5 条，设计预期 4 failed / 1 passed
..\..\venv\Scripts\python.exe runlog.py -m pytest -q
```

> 基线命令的退出码会是 `1`（因为有失败），这是**正常的**；看 `run.log` 末尾的 `4 failed, 1 passed`。`[EXIT 1]` 不代表环境坏。
>
> 如果 2.1 的 `check_env.py` 出现 `FAIL`，先按它给的“修复”处理；允许的 SKIP 只有 flask（实验 5 前）/ Playwright（实验 8 前）。实验 7 只需要 pytest，通常不会有 FAIL。

自查：

| 命令 | 预期 |
|---|---|
| 2.1 `-V` | `Python 3.12.x` |
| 2.1 `pip list` | 有 `pytest`（本机 9.0.3） |
| 2.1 `check_env.py` | `FAIL 0`，SKIP 只在允许项里 |
| 2.2 基线 | `4 failed, 1 passed`；失败的是 `test_deposit_rounding`、`test_minimum_balance`、`test_transfer_to_frozen_account`、`test_freeze_writes_audit_txn`；通过的是 `test_seq_unique` |

**如果失败数不是 4/1**：先看是否是 `ModuleNotFoundError: app`（没在 lab7 目录跑）、`pytest: command not found`（没用 `..\..\venv\Scripts\python.exe -m pytest`）或服务/端口问题（本实验不需要服务，没有端口）。不要改断言。

### 2.3 把基线和环境填进 report（先填这一轮）

- 把 2.1 的 `-V`、`pip list` 相关行、`check_env.py` 汇总行贴进 `report.md` §2 的 `【待填】`。
- 把 2.2 的最后两三行贴进 `report.md` §3.1。
- 把 `report.md` §3.1 的判断保留为“任务包设计的红，不是环境坏了”。
- 分数栏、日期、用时、AI 第 2/3 轮等先留着，最后再填。

## 3. 先在 main 提交 lab7 文档与基线（C1）

**目的**：让后面的 `fix BUG-01` 提交只包含 `app/bank.py`。如果先建分支再提交，文档会跟修复提交混在一起。

```powershell
cd D:\zzz\test\00

# 先看将要提交什么；应该只有 lab_kit/lab7 下的文件
git status --short lab_kit/lab7

git add lab_kit/lab7/defects/BUG-01.md lab_kit/lab7/defects/BUG-02.md lab_kit/lab7/defects/BUG-03.md lab_kit/lab7/report.md lab_kit/lab7/run.log lab_kit/lab7/runlog.py lab_kit/lab7/GUIDE.md

# 再确认一次；不应出现 lab1-6 的任何文件，也不应有 app/bank.py
git diff --cached --name-only

git commit -m "lab7: 缺陷单、报告骨架与基线证据"
git log --oneline -1
```

> 如果 `git diff --cached --name-only` 里出现别的实验文件：立刻 `git reset` 取消暂存，然后用上面的路径限定重新 `git add`。**不要** `git commit`。
>
> 如果此时 `lab7/GUIDE.md` 你不想进仓库，可以不 add 它；但 `defects/`、`report.md`、`run.log`、`runlog.py` 要提交。

记下 C1 的短哈希，后面填进报告/指南的占位符。

## 4. 建修复分支

```powershell
cd D:\zzz\test\00
git checkout -b fix/BUG-01
git branch --show-current
```

预期输出 `fix/BUG-01`。从这一刻起**只在 lab7 改 `app/bank.py` 的 `deposit()`**；不要改 `tests/`。

## 5. 只修 BUG-01（精确改法）

打开 `D:\zzz\test\00\lab_kit\lab7\app\bank.py`，做两处修改。

### 5.1 文件顶部加 import 和 helper

在 `class BankError` 之前加：

```python
from decimal import Decimal, ROUND_HALF_UP

_CENT = Decimal("0.01")


def _round2(value):
    """按 SPEC §2 的四舍五入保留 2 位小数；返回 float 以保持既有账户接口。"""
    return float(value.quantize(_CENT, rounding=ROUND_HALF_UP))
```

### 5.2 只改 `deposit()` 里的一行

原来的：

```python
        acc["balance"] += amount
```

改成：

```python
        acc["balance"] = _round2(Decimal(str(acc["balance"])) + Decimal(str(amount)))
```

改完的 `deposit()` 应是这样：

```python
    def deposit(self, acc_id, amount):
        acc = self._get(acc_id)
        if amount <= 0:
            raise BankError("E_AMOUNT")
        acc["balance"] = _round2(Decimal(str(acc["balance"])) + Decimal(str(amount)))
        self._log("deposit", acc_id, amount)
        return acc["balance"]
```

**不要做的事**

- 不要改 `test_deposit_rounding` 的断言（`== 100.01` 不能改成 `== 100.005`）。
- 不要改 `withdraw()`、`transfer()`、`freeze()`（BUG-02/03、X-01 本次不修）。
- 不要用内置 `round()`；本修复只用 `Decimal.quantize(..., ROUND_HALF_UP)`。
- 不要把 `Decimal` 直接存进 `accounts`（`Decimal("100.01") == 100.01` 是 `False`，现有测试会挂）；计算用 `Decimal`，量化后转 `float` 落库。
- 不要在 `fix/` 之外改 `bank.py`；不要用 `git stash`/手工拷贝把缺陷抹掉。

### 5.3 自查 diff（提交前）

```powershell
cd D:\zzz\test\00
git diff -- lab_kit/lab7/app/bank.py
```

预期：只有顶部 import/helper、`deposit()` 的一行变化。**不能出现 `tests/` 的 diff**。

## 6. 修复后验证（修复后两段，追加到 run.log）

```powershell
cd D:\zzz\test\00\lab_kit\lab7

# 6.1 目标用例：应 1 passed
..\..\venv\Scripts\python.exe runlog.py -m pytest -q tests/test_bank.py::test_deposit_rounding

# 6.2 全量：应 3 failed, 2 passed（目标转绿，其余 3 条仍红）
..\..\venv\Scripts\python.exe runlog.py -m pytest -q
```

> 修复后全量里的 `3 failed` 必须仍然是：`test_minimum_balance`、`test_transfer_to_frozen_account`、`test_freeze_writes_audit_txn`。如果 `test_deposit_rounding` 仍红，先看是不是 `Decimal`/float 比较问题或改错了地方；如果另外 3 条里有一条变绿了，说明你修超范围了，回退重做。

### 6.3 把修复后的结果填进 report

- §3.2 步骤 7 的结果：`1 passed` / `3 failed, 2 passed`。
- §3.3 的“修复后”统计。
- §3.6 验证命令的结果。
- §3.7 回归结果。
- §3.3 表 C 的“实际”列：用 6.2 的原始失败断言替换 `【待填】`（读码预期可删）。
- `report.md` 顶部“起草阶段没有运行测试”那句，等全部填完后可删或改成“本人已实跑”。

## 7. 提交修复（C2），合回 main（C3）

### 7.1 提交修复

```powershell
cd D:\zzz\test\00

# 只暂存 bank.py；不要 add 其他文件
git add lab_kit/lab7/app/bank.py
git diff --cached --name-only
# 预期只输出：lab_kit/lab7/app/bank.py

git commit -m "fix BUG-01: 存款余额未按 SPEC §2 保留两位小数"
git log --oneline -1
```

记下这条 **fix 提交的短哈希**（下面叫 `C2`），填进缺陷单 BUG-01 的“已修复（提交 …）”。

### 7.2 合回 main

```powershell
git checkout main
git merge --no-ff fix/BUG-01 -m "merge fix BUG-01"
git log --oneline --graph -5
```

预期能看到：`merge fix BUG-01` 的 merge 提交，以及它下面的 `fix BUG-01: ...` 提交。

> `git checkout main` 时 `run.log` 是未提交修改（修复后追加），会被带到 main；这是正常的。**不要**在切换前 `git add` 它——它要跟最终报告一起作为 C4 提交。

### 7.3 检查“只修目标”

```powershell
git diff 6e90210 -- lab_kit/lab7/tests/test_bank.py
git diff 6e90210 -- lab_kit/lab7/app/bank.py
```

- 第一条应为空（测试没改）。
- 第二条应只有 `Decimal` helper + `deposit()` 一行。

## 8. 回填缺陷单/报告，做最终提交（C4）

### 8.1 填缺陷单状态

三个文件里的 `【待填：日期】` / `【待填：fix 提交短哈希】` 全部换成真实值。建议用今天日期（本机当前 2026-12-28；以你实际执行为准）：

- **BUG-01**：新建 → 指派 → 已修复（`C2`）→ 已验证（目标 1 passed；全量 3 failed/2 passed）→ 关闭。
- **BUG-02**：新建 → 指派 → 本迭代不修（只修 BUG-01 的范围限制）。
- **BUG-03**：新建 → 指派 → 本迭代不修（S2，发布阻塞条件）。

> 缺陷单里的“实际结果”是按代码读出来的；跑完 `run.log` 后如果与你的失败断言文字不同，按你的输出改。**不能改成和实现一致、和 SPEC 不一致的值**。

### 8.2 填报告

按报告里的 `【待填】` 逐个替换：

1. §2 环境输出、自检汇总、第一个问题；
2. §3.1 基线原始输出；
3. §3.2 结果列；
4. §3.3 表 C 的“实际”列、测试统计；
5. §3.4 状态流转里的日期、C2 哈希、验证输出；
6. §3.6 目标/全量结果；
7. §3.7 回归结果；
8. §6 第 2、3 轮 AI 留痕；
9. §7 第 ④ 行“回归”状态、自评分；
10. §8 附录 B 的 `git log`、`git show`、`git diff` 输出。

**第 2/3 轮 AI 留痕**：至少 3 轮。可以另开聊天问：

- 第 2 轮：`只依据 D:\zzz\test\00\lab_kit\lab7\SPEC.md 和 D:\zzz\test\00\lab_kit\lab7\app\bank.py，不要运行代码。逐条列出所有不符合 SPEC 的行为，按 SPEC 条款编号、严重程度 S1-S4、优先级 P1-P3 给出理由，并指出哪些是规格没定义清楚的模糊点。`
- 第 3 轮：`审查这个修复：只改 deposit()，用 Decimal(str(balance))+Decimal(str(amount)) 后 quantize(Decimal("0.01"), ROUND_HALF_UP)，再 float 落库。请回答：①有没有用内置 round()；②会不会让 test_minimum_balance/test_transfer_to_frozen_account/test_freeze_writes_audit_txn 变绿；③为什么不直接把 Decimal 存进 accounts；④有没有超出 BUG-01 范围。`
- 把 AI 回答的关键几句、你采纳/不采纳及理由、你核对的方式填进 §6。**不采纳也要写理由**，这正是 A2。

### 8.3 最终提交

```powershell
cd D:\zzz\test\00

git status --short lab_kit/lab7
git add lab_kit/lab7/report.md lab_kit/lab7/defects/BUG-01.md lab_kit/lab7/defects/BUG-02.md lab_kit/lab7/defects/BUG-03.md lab_kit/lab7/run.log
# 如果 GUIDE.md/runlog.py 还没提交且你想收进去，再加：
# git add lab_kit/lab7/GUIDE.md lab_kit/lab7/runlog.py

git diff --cached --name-only
git commit -m "lab7: 回填回归证据、缺陷流转与报告"
git log --oneline --graph -6
```

> 如果 `report.md` 里还有 `【待填】` 或 `【读码】`，先填完/核对完再提交。`run.log` 不要手工编辑，它应该已经由 `runlog.py` 写好。

## 9. 最终自查（交前逐条打勾）

```powershell
cd D:\zzz\test\00
git branch --show-current        # 应为 main
git status --short lab_kit/lab7  # 应为空（或只剩你故意没提交的 GUIDE.md）
git diff 6e90210 -- lab_kit/lab7/tests/test_bank.py   # 应为空
git diff 6e90210 --stat -- lab_kit/lab7/app/bank.py   # 只 bank.py
git log --oneline --graph -6
```

逐条确认：

- [ ] 基线 4 failed / 1 passed，修复后 3 failed / 2 passed；目标 `test_deposit_rounding` 转绿。
- [ ] `tests/test_bank.py` 完全没改。
- [ ] `app/bank.py` 只在 `fix/BUG-01` 分支改，diff 只有 `deposit()` + helper；没有 `round(` 调用。
- [ ] 3 张缺陷单 10 项齐全，严重程度/优先级有依据，引用了 SPEC 条款。
- [ ] BUG-01 有“已修复（C2）→ 验证 → 关闭”的记录；BUG-02/03 停在“已指派”。
- [ ] `run.log` 有环境、基线、修复后目标、修复后全量四段；UTF-8、无手改。
- [ ] 报告 §6 有三轮 AI 留痕，§7 已自评。
- [ ] 至少 3 次 Git 提交（C1、C2、C4；merge 算 C3）。
- [ ] 发布建议是 Conditional Go，且写清“BUG-03 S2 未修，发布前不修则 No-Go”。

## 9.5 上传命名（按平台要求）

平台每次最多 5 个附件、单文件 ≤8MB。建议命名：

- `HW-LAB7_3224004386_钟籽妍_report.md`
- `HW-LAB7_3224004386_钟籽妍_run.log`
- 缺陷单：`HW-LAB7_3224004386_钟籽妍_BUG-01.md`、`..._BUG-02.md`、`..._BUG-03.md`（或沿用 `BUG-01.md`，以平台要求为准）

共 5 个附件；`runlog.py`、`GUIDE.md` 不必上传。若平台只允许 2 个附件，则交 `report.md` + `run.log`，缺陷单已在报告 §3.4 完整嵌入。

## 10. 常见坑

| 现象 | 原因 | 处理 |
|---|---|---|
| `git commit` 报 `Please tell me who you are` | 没配 Git 身份 | `git config --global user.name "你的名字"`、`git config --global user.email "你的邮箱"`，再重试提交 |
| 基线 4 failed 以为环境坏了 | 任务包设计好的起点 | 不要修测试；把它当缺陷源 |
| 全量 5 passed | 改了断言，或把 BUG-02/03 一并修了 | 回退；只允许 `deposit()` 一行改，其余仍红 |
| `test_deposit_rounding` 仍红 | 用了 `round()`、或 `Decimal` 直接落库导致 `Decimal == float` 为 False、或 `str()` 用错 | 用 `Decimal(str(...)).quantize(..., ROUND_HALF_UP)`，量化后 `float(...)` |
| `run.log` 是二进制/乱码 | PowerShell `>` 默认 UTF-16LE | 用 `runlog.py`，不要用 `>` |
| 修复提交里混进 report/其他实验 | 用了 `git add -A` 或先建分支后提交文档 | 先 C1 提交文档、再建分支；每次 `git diff --cached --name-only` 复核；C2 只 add `bank.py` |
| 缺陷单只有标题/没有实际期望 | 没按模板 10 项写 | 对照 `BUG-01.template.md` 补；实际值以 `run.log` 为准 |
| AI 第 2/3 轮留空 | 没实际问 | 用 §8.2 的提示词另开聊天问，贴关键输出；整节空白按未完成处理 |
| 发布建议给了 Go | 忽略 BUG-03（S2） | 改成 Conditional Go 或 No-Go；有 S1/S2 未关不能 Go |

## 11. 一次性关键命令汇总（复制用）

```powershell
# A. 基线（先做）
cd D:\zzz\test\00\lab_kit\lab7
..\..\venv\Scripts\python.exe runlog.py --reset -V
..\..\venv\Scripts\python.exe runlog.py -m pip list
..\..\venv\Scripts\python.exe runlog.py ..\check_env.py --no-ui
..\..\venv\Scripts\python.exe runlog.py -m pytest -q

# B. C1：在 main 提交文档 + 基线
cd D:\zzz\test\00
git add lab_kit/lab7/defects/BUG-01.md lab_kit/lab7/defects/BUG-02.md lab_kit/lab7/defects/BUG-03.md lab_kit/lab7/report.md lab_kit/lab7/run.log lab_kit/lab7/runlog.py
git diff --cached --name-only
git commit -m "lab7: 缺陷单、报告骨架与基线证据"

# C. 建分支，只改 deposit()
git checkout -b fix/BUG-01
# 用编辑器改 lab_kit/lab7/app/bank.py：加 Decimal helper，改 deposit 一行

# D. 修复后验证
cd D:\zzz\test\00\lab_kit\lab7
..\..\venv\Scripts\python.exe runlog.py -m pytest -q tests/test_bank.py::test_deposit_rounding
..\..\venv\Scripts\python.exe runlog.py -m pytest -q

# E. C2 + C3
cd D:\zzz\test\00
git add lab_kit/lab7/app/bank.py
git diff --cached --name-only
git commit -m "fix BUG-01: 存款余额未按 SPEC §2 保留两位小数"
git checkout main
git merge --no-ff fix/BUG-01 -m "merge fix BUG-01"

# F. 回填缺陷单/报告后 C4
git add lab_kit/lab7/report.md lab_kit/lab7/defects/BUG-01.md lab_kit/lab7/defects/BUG-02.md lab_kit/lab7/defects/BUG-03.md lab_kit/lab7/run.log
git commit -m "lab7: 回填回归证据、缺陷流转与报告"
```
