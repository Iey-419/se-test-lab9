# BUG-01 存款金额未按分四舍五入，余额出现三位小数

- 环境：Windows 11 · Python 3.12.7 · pytest 9.0.3；仓库 `D:\zzz\test\00`（基线提交 `6e90210`）；工作目录 `lab_kit\lab7`
- 前置条件：`Bank()` 已开户 `A=100.0`、`B=50.0`，账户均未冻结
- 严重程度：S2（严重）
- 优先级：P1（立即）
- 依据：`SPEC.md §2` 明确“存款：金额 > 0；余额保留 **2 位小数**（四舍五入）”，`§7` 再次要求“所有金额对外显示保留 2 位小数”。存款是核心账务入口，错误会静默写进余额，后续取款/转账继续使用该值；不崩溃、不阻断交易，所以不是 S1，但资金精度错误必须立即修，所以是 S2/P1。
- 根因：`deposit()` 直接用二进制浮点做 `acc["balance"] += amount`，没有按“分”量化，也没有使用 `Decimal` + `ROUND_HALF_UP`。
- 影响范围：所有 `deposit()` 调用；依赖存款后余额的 `withdraw()` / `transfer()`；流水中的 `amount` 仍记录原始值，属于同一金额显示问题的另一个观察点（见报告 X-04）。

## 复现步骤

1. 进入实验目录：

   ```powershell
   cd D:\zzz\test\00\lab_kit\lab7
   ```

2. 运行对应用例：

   ```powershell
   ..\..\venv\Scripts\python.exe -m pytest -q tests/test_bank.py::test_deposit_rounding
   ```

3. 直接查看余额（可选）：

   ```powershell
   ..\..\venv\Scripts\python.exe -c "from app.bank import Bank; b=Bank(); b.open_account('A',100.0); b.deposit('A',0.005); print(b.accounts['A']['balance'])"
   ```

## 实际结果

`test_deposit_rounding` 失败；`A` 存入 `0.005` 后余额为 `100.005`，不等于期望的 `100.01`（以本次 `run.log` 的失败断言为准）。

## 期望结果

按 `SPEC.md §2`，`100.0 + 0.005 = 100.005`，四舍五入保留 2 位小数应为 `100.01`；存入后 `bank.accounts["A"]["balance"] == 100.01`，该用例通过。

## 状态流转记录

- 【待填：日期】新建（发现人：钟籽妍）
- 【待填：日期】指派给 钟籽妍
- 【待填：日期】已修复（提交 【待填：fix 提交短哈希】），修改 `lab_kit/lab7/app/bank.py` 的 `deposit()`：用 `Decimal` 计算并 `ROUND_HALF_UP` 保留 2 位后转回 `float`；未改 `tests/`。
- 【待填：日期】已验证：`test_deposit_rounding` 通过；全量回归为目标用例转绿、其余 3 条仍失败（详见 `run.log`）；验证输出已贴入报告 §3.7。
- 【待填：日期】关闭
