# BUG-03 取款未强制最低余额 10 元，余额可被取到 5 元

- 环境：Windows 11 · Python 3.12.7 · pytest 9.0.3；仓库 `D:\zzz\test\00`（基线提交 `6e90210`）；工作目录 `lab_kit\lab7`
- 前置条件：`Bank()` 已开户 `A=100.0`、`B=50.0`，账户均未冻结
- 严重程度：S2（严重）
- 优先级：P2（本迭代）
- 依据：`SPEC.md §3` 明确“取款……**取款后余额不得低于 10 元**（最低余额），否则 `E_NO_BALANCE`”。当前允许把余额取到 5 元，直接违反账户最低余额规则，影响资金风险控制；不阻断系统、不造成崩溃，故 S2。属于本迭代必须处理的业务规则，但可通过运营复核/人工拦截临时缓解，定 P2；若发布前仍未修，发布建议应为 No-Go。
- 根因：`withdraw()` 只检查 `acc["balance"] - amount < 0`，把“不得为负”当成了“不得低于最低余额 10”，没有 `< 10` 的判断。
- 影响范围：所有取款；取款后余额落在 `[0, 10)` 的账户；对应 `test_minimum_balance`。转账是否也受最低余额约束在 `SPEC.md` 未写明，列为规格模糊点，不并入本单。

## 复现步骤

1. 进入实验目录：

   ```powershell
   cd D:\zzz\test\00\lab_kit\lab7
   ```

2. 运行对应用例：

   ```powershell
   ..\..\venv\Scripts\python.exe -m pytest -q tests/test_bank.py::test_minimum_balance
   ```

3. 直接查看结果（可选）：

   ```powershell
   ..\..\venv\Scripts\python.exe -c "from app.bank import Bank; b=Bank(); b.open_account('A',100.0); b.withdraw('A',95.0); print(b.accounts['A']['balance'])"
   ```

## 实际结果

`test_minimum_balance` 失败：`Failed: DID NOT RAISE <class 'app.bank.BankError'>`（`tests/test_bank.py:24`）；`withdraw("A", 95.0)` 没有抛出 `BankError`，取款成功，`A=5.0`（见 `run.log` 第 4 段）。

## 期望结果

按 `SPEC.md §3`，`100.0 - 95.0 = 5.0 < 10.0`，应拒绝取款并抛出 `BankError("E_NO_BALANCE")`；`A` 的余额保持 `100.0`。

## 状态流转记录

- 2026-12-31 新建（发现人：钟籽妍）
- 2026-12-31 指派给 钟籽妍
- 2026-12-31 本次实验不修（本实验只允许修 BUG-01）；按 P2 建议在产品本迭代处理（S2，发布阻塞条件）。修复建议：`withdraw()` 在 `amount <= 0` 与冻结检查之后，把阈值从 `0` 改为 `10`（例如 `if acc["balance"] - amount < 10: raise BankError("E_NO_BALANCE")`）；补回归断言“失败时余额不变”。已转入遗留缺陷清单（S2/P2）。
