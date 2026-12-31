#### 第二轮
只依据 D:\zzz\test\00\lab_kit\lab7\SPEC.md 和 D:\zzz\test\00\lab_kit\lab7\app\bank.py，不要运行代码。逐条列出所有不符合 SPEC 的行为，按 SPEC 条款编号、严重程度 S1-S4、优先级 P1-P3 给出理由，并指出哪些是规格没定义清楚的模糊点。

下面只依据 `SPEC.md` 与 `bank.py` 做缺陷判定。严重度定义：**S1** 资金/核心业务规则失效；**S2** 功能、审计或数据完整性缺失；**S3** 展示/一致性风险；**S4** 低影响。优先级：**P1** 立即修；**P2** 本轮修；**P3** 可排期。

## 一、明确不符合 SPEC 的行为

| 编号 | SPEC 条款 | 不符合行为（代码证据） | 严重度 | 优先级 | 理由 |
|---|---|---|---|---|---|
| D01 | §3 取款 | `withdraw` 只判断 `acc["balance"] - amount < 0`，未判断取款后余额是否低于 10 元。例：余额 15 取 10，代码会接受并剩 5，按 SPEC 应抛 `E_NO_BALANCE`。 | **S1** | **P1** | 最低余额是取款核心限制，代码允许余额跌破 10，直接违反 §3。 |
| D02 | §4 转账 | `transfer` 只检查 `if s["frozen"]`，未检查转入账户 `d["frozen"]`。转入账户冻结时仍可转入。 | **S1** | **P1** | SPEC 明确“任一账户冻结则拒绝”，代码漏判转入方冻结，资金可进入冻结账户。 |
| D03 | §5 冻结审计 | `freeze` 只设置 `acc["frozen"] = True`，未调用 `_log("freeze", ...)`，不产生 `type=freeze` 流水。 | **S2** | **P1** | §5 强制冻结/解冻必须写审计流水，冻结无流水属审计缺失。 |
| D04 | §5 解冻审计/功能 | `Bank` 没有 `unfreeze` 方法，无法执行解冻，也无法产生 `type=unfreeze` 流水。 | **S2** | **P1** | §5 明确包含解冻及 `unfreeze` 流水，当前功能缺失。 |
| D05 | §6 流水字段 | `_log` 生成的流水只有 `seq/type/acc/amount/other`，没有时间戳；`statement` 返回的记录同样无时间戳。 | **S2** | **P1** | §6 要求每条流水包含 `type/acc/amount/时间戳`，时间戳是必填字段。 |
| D06 | §7（并涉 §2/§3/§4 余额一致性） | `withdraw` 的 `acc["balance"] -= amount`、`transfer` 的 `s["balance"] -= amount` / `d["balance"] += amount` 均未调用 `_round2`，余额可能出现超过 2 位小数或浮点尾差。 | **S2** | **P2** | SPEC §7 要求所有金额对外显示保留 2 位；取款/转账后余额未按 2 位四舍五入，返回值和流水金额不一致。 |
| D07 | §7 金额显示 | `_round2` 返回 `float`，`10.50` 会变成 `10.5`；`open_account` 直接存 `float(balance)`，`deposit/withdraw/transfer/statement` 返回或记录金额也未统一格式化为 2 位小数。 | **S3** | **P2** | 即使数值四舍五入正确，`float` 也不能保证“对外显示 2 位小数”；若“显示”要求字符串 `10.50`，当前全部不满足。 |

> 说明：`_seq` 在现有 `_log` 中递增，已生成流水的 `seq` 满足全局唯一、单调递增；但因 D03/D04 缺少冻结/解冻流水，§5 审计链路不完整。

## 二、规格未定义清楚的模糊点（不直接算缺陷）

| 编号 | 模糊点 | 依据/表现 |
|---|---|---|
| A1 | 开户余额为负时的错误码未定义 | §1 只写“余额 >= 0，重复开户 → `E_DUP_ACCOUNT`”，未规定负数余额错误码；代码用 `E_AMOUNT`。 |
| A2 | 存款/取款/转账金额 `<= 0` 的错误码未定义 | §2/§3/§4 只写“金额 > 0”，未给错误码；代码统一用 `E_AMOUNT`。 |
| A3 | 冻结与金额非法同时发生时的判定优先级未定义 | 如冻结账户取款 `amount<=0`，代码先返回 `E_AMOUNT`，SPEC 未规定先 `E_FROZEN` 还是先 `E_AMOUNT`。 |
| A4 | §4“任一账户冻结则拒绝”未明确错误码 | §3 取款冻结写 `E_FROZEN`，§4 转账只写“拒绝”，未明确转入方冻结也返回 `E_FROZEN`。 |
| A5 | 最低余额 10 元是否约束转账未定义 | §3 明确“取款后余额不得低于 10 元”；§4 转账只写“余额不足 → `E_NO_BALANCE`”，未说明转账是否也要保持 ≥10。 |
| A6 | 解冻接口签名、重复冻结/重复解冻/解冻未冻结账户的行为和错误码未定义 | §5 只要求写 `freeze/unfreeze` 流水，未定义 `unfreeze(acc_id)` 及异常。 |
| A7 | 冻结/解冻流水的 `acc`、`amount` 取值未定义 | §6 要求流水含 `acc/amount`，但冻结/解冻金额应填 0 还是原余额未说明。 |
| A8 | 转账流水是否双方各写一条未定义 | 代码只写一条 `acc=src`、`other=dst`；§6 未明确转入方是否也要独立流水。 |
| A9 | 时间戳格式未定义 | §6 只要求“时间戳”，未规定字段名、格式、时区。 |
| A10 | “对外显示保留 2 位小数”是数值四舍五入还是字符串格式化未定义 | 代码返回 `float`；若要求 `"10.50"` 字符串则 D07 明确；若只要求数值近似则需确认。 |
| A11 | 开户余额是否要立即按 2 位四舍五入未定义 | §1 只要求 `balance >= 0`，§2 只写存款余额保留 2 位；`open_account` 直接 `float(balance)`。 |
| A12 | 冻结账户是否允许存款未定义 | §3 只限制取款，§4 限制转账；代码允许向冻结账户存款。 |

**结论**：明确缺陷共 7 条，其中 D01（取款最低余额）和 D02（转入冻结未拒绝）是 S1/P1 资金规则缺陷；D03–D05 是审计/流水必填缺失；D06–D07 是金额 2 位小数与显示一致性问题。其余列出的多为 SPEC 未定义错误码、优先级和边界语义，不能直接判为代码缺陷。

#### 第三轮
审查这个修复：只改 deposit()，用 Decimal(str(balance))+Decimal(str(amount)) 后 quantize(Decimal("0.01"), ROUND_HALF_UP)，再 float 落库。请回答：①有没有用内置 round()；②会不会让 test_minimum_balance/test_transfer_to_frozen_account/test_freeze_writes_audit_txn 变绿；③为什么不直接把 Decimal 存进 accounts；④有没有超出 BUG-01 范围。

**① 有没有用内置 `round()`？**  
没有。该修复用的是 `Decimal(str(...)) + Decimal(str(...))`，再 `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`，最后 `float` 落库；没有调用 Python 内置 `round()`。舍入方向符合 SPEC §2 的四舍五入要求。

**② 会不会让这三个测试变绿？**  
**不会。** 只改 `deposit()` 不影响这三条路径：  
- `test_minimum_balance` 走 `withdraw()`，检查取款后余额不得低于 10 元；  
- `test_transfer_to_frozen_account` 走 `transfer()`，检查转入方冻结应拒绝；  
- `test_freeze_writes_audit_txn` 走 `freeze()`，检查冻结应写 `type=freeze` 流水。  
这三条都不经过 `deposit()`。而且原 `deposit()` 已经是 `_round2(Decimal(str(acc["balance"])) + Decimal(str(amount)))`，等价于该修复，所以测试状态不会改变。

**③ 为什么不直接把 `Decimal` 存进 `accounts`？**  
按代码注释，`_round2` “返回 float 以保持既有账户接口”。当前 `accounts[*]["balance"]`、`open_account`、`deposit/withdraw/transfer` 的返回及 `statement` 记录都按 `float` 组织；直接改存 `Decimal` 会改变返回类型、比较和序列化行为，可能破坏既有调用方。SPEC §7 只要求“对外显示保留 2 位小数”，未要求内部存储类型，因此不是必须改存储层。但代价是 `float` 落库后 `10.50` 可能显示为 `10.5`，显示两位小数问题仍需在展示层处理。

**④ 有没有超出 BUG-01 范围？**  
要看 BUG-01 的定义：  
- 若 BUG-01 是“`deposit` 金额舍入/保留 2 位小数”的缺陷：改动只在 `deposit()`，**未超出范围**；但它与原实现等价，基本没有实际修复效果，且不能解决 `withdraw/transfer` 未做 `_round2` 的问题，也不能保证对外显示 `10.50`。  
- 若 BUG-01 是取款最低余额（D01）或转账/审计类缺陷：只改 `deposit()` 就是**改错位置**，完全没覆盖 BUG-01，也不会让上述三条测试变绿。  

**结论**：该修复没有用内置 `round()`，但 `deposit()` 原本已是同一写法；只改它不会让 `test_minimum_balance`、`test_transfer_to_frozen_account`、`test_freeze_writes_audit_txn` 变绿，也不应期待它修掉取款最低余额、转账冻结或冻结审计缺陷。