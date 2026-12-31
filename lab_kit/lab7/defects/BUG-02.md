# BUG-02 向冻结账户转账未被拒绝

- 环境：Windows 11 · Python 3.12.7 · pytest 9.0.3；仓库 `D:\zzz\test\00`（基线提交 `6e90210`）；工作目录 `lab_kit\lab7`
- 前置条件：`Bank()` 已开户 `A=100.0`、`B=50.0`，其中 `B` 已冻结（`bank.freeze("B")`），`A` 未冻结
- 严重程度：S3（一般）
- 优先级：P2（本迭代）
- 依据：`SPEC.md §4` 要求“转账……**任一账户冻结则拒绝**”，当前只检查转出方，转入方冻结仍能收款，冻结控制被绕过。该缺陷不阻断正常交易，也不会直接造成余额算错；转出方仍受冻结/余额检查保护，且前端可临时禁止向冻结账户发起转账，因此定 S3/P2，而不是 S1/S2。
- 根因：`transfer()` 只写了 `if s["frozen"]: raise BankError("E_FROZEN")`，没有检查 `d["frozen"]`。
- 影响范围：所有以冻结账户为转入方的转账；冻结账户仍可接收资金，违反 `§4`“任一账户冻结则拒绝”的边界；对应 `test_transfer_to_frozen_account`。

## 复现步骤

1. 进入实验目录：

   ```powershell
   cd D:\zzz\test\00\lab_kit\lab7
   ```

2. 运行对应用例：

   ```powershell
   ..\..\venv\Scripts\python.exe -m pytest -q tests/test_bank.py::test_transfer_to_frozen_account
   ```

3. 直接查看结果（可选）：

   ```powershell
   ..\..\venv\Scripts\python.exe -c "from app.bank import Bank; b=Bank(); b.open_account('A',100.0); b.open_account('B',50.0); b.freeze('B'); b.transfer('A','B',10.0); print(b.accounts['A']['balance'], b.accounts['B']['balance'])"
   ```

## 实际结果

`test_transfer_to_frozen_account` 失败：`Failed: DID NOT RAISE <class 'app.bank.BankError'>`（`tests/test_bank.py:31`）；没有抛出 `BankError`，转账成功，`A=90.0`、`B=60.0`（见 `run.log` 第 4 段）。

## 期望结果

按 `SPEC.md §4`，`B` 已冻结，转账应被拒绝并抛出 `BankError("E_FROZEN")`；转账前后余额不变，`A=100.0`、`B=50.0`。

## 状态流转记录

- 2026-12-31 新建（发现人：钟籽妍）
- 2026-12-31 指派给 钟籽妍
- 2026-12-31 本次实验不修（本实验只允许修 BUG-01，见 `lab7/README.md` 与 `WORKFLOW.md`）；按 P2 建议在产品本迭代处理。修复建议：`transfer()` 在扣款前同时检查 `s["frozen"]` 与 `d["frozen"]`，任一为真抛 `E_FROZEN`；补回归断言“失败后双方余额均不变”。已转入遗留缺陷清单（S3/P2）。
