# 过度 Mock 清单（lab4）

- 被测对象：`app/order/service.py` 的 `OrderService`
- 外部依赖：`app/order/clients.py` 的 `InventoryClient` / `NotifyClient`
- 工作副本：`tests/test_order_mock_work.py`（自带 `tests/test_order_mock.py` 不改）
- 规格依据：`SPEC.md` R1–R7

## 1. 判断法：一条 Mock 什么时候算"过度"？

拿到一条用了 Mock 的测试，按下面 4 问检查。**第 1 问答"是"或第 3 问答"会"，就基本可以判为过度 Mock。**

1. **被测对象还是真的吗？**
   如果把 `OrderService` 本身、它的 `place_order`，或整个 `app.order.service` 模块替换掉了，
   业务逻辑一行都没跑，这条测试只是在验证 Mock 自己的返回值 → 过度。
2. **替身替掉的是"外部边界"还是"本节要验证的逻辑"？**
   Mock 的合法位置是跨进程/网络/IO 的边界：库存客户端、短信客户端。
   R1 的 `qty<=0` 拦截、R3 的 `total = qty * unit_price` 与两位小数、R5 的通知失败降级，
   都属于被测逻辑，必须真实执行；把它们也 Mock 掉 → 过度。
3. **把被测代码删掉或改错，这条测试还会绿吗？**
   如果会绿，说明断言没落在真实行为上，断的是自己刚设的 `return_value` / `side_effect` → 过度。
   最省事的验证：临时把 `service.py` 里一句改成明显错的（跑完立刻复原），测试必须变红；
   仍然绿就是没真正测到。
4. **断言的是可观察行为，还是实现细节？**
   - 应该断言：返回值（R6）、依赖被调用的次数与关键参数（R4）、抛出的异常（R1/R2）。
   - 不应该断言：内部私有方法、调用顺序、完整中文文案的每个字——这些不是 SPEC 的契约，
     实现一重构就误报。

> 第 2 轮 AI 审查后补两条可操作判据：
> 5. **白名单判据**：列出所有 `Mock`/`patch` 目标，只允许 `InventoryClient.reserve` 与
>    `NotifyClient.send`（或其注入实例）。出现 `patch("app.order.service.OrderService")`、
>    替换 `OrderError`、预置 `total`/返回值、Mock 业务函数或金额计算，直接判过度 Mock。
> 6. **证据链判据**：测试必须出现真实的 `OrderService(inv, notify)` 且调用 `svc.place_order(...)`；
>    所有断言只能读取这次调用产生的返回值、异常、依赖调用记录。禁止直接调用 `mock.send(...)`
>    后断言自己设置的 `return_value`/`side_effect`，也禁止把预设的 `return_value` 当业务结果。

> 注意区分两个相反的问题：
> - **过度 Mock**：替身放错层级、降低了真实性（本清单）。
> - **Mock 不足**：位置对，但只设 `return_value`、不校验调用（O3/O4/O5 都属这一类）。
> 两者经常同时出现：把依赖 Mock 得太多，却又只断言返回值。

## 2. 过度 Mock / Mock 不足清单

> 分类（第 2 轮 AI 审查后确认）：**O1、O2、O6、O7 是真过度 Mock（4 条，满足 ≥4）**；
> **O3、O4、O5 不是过度 Mock，而是 Mock 不足**（位置对，但断言/替身过松），保留在表中作对照。

| 编号 | 过度 Mock 的写法（本实验上下文） | 掩盖了哪段真实逻辑 / 抓不到什么缺陷 | 正确做法（改法） |
|---|---|---|---|
| O1 | 把被测对象自己 Mock 掉：`svc = Mock(); svc.place_order.return_value = {"status": "created"}; assert svc.place_order(...)["status"] == "created"`（即自带 `test_order_mock.py` 里的反面例子） | `OrderService.place_order` 一行都没执行：R1 的 qty 校验、R2 的库存失败、R3 的金额计算、R5 的通知降级全没跑；无论怎么改坏 service 都绿 | 保留真实的 `OrderService`，只 Mock 两个依赖：`svc = OrderService(inv, notify)`，断言返回值与 `inv.reserve` / `notify.send` 的调用 |
| O2 | 用 `mock.patch` 替换被测类或整个业务模块：`patch("app.order.service.OrderService")` 后再调用 `place_order` | 与 O1 同类：被测逻辑被整个替换，常量/异常类也可能被一起换掉；测试通过不能说明真实模块正确 | 不 patch 被测模块；需要隔离的是 `InventoryClient` / `NotifyClient`，优先用构造器注入的手写 Stub 或 Mock |
| O3 | 只设返回值、不验交互：`inv = Mock(); inv.reserve.return_value = True`，后面只断言 `result`，不加 `assert_called_once_with` | 传错 sku/qty、把 `reserve` 调了两次、调用方法名写错都发现不了；R3/R4 的"参数对不对"完全没测 | 补交互断言：`assert_called_once()`，参数校验兼容位置/关键字（AI 第 1 轮建议） |
| O4 | 用返回值断言代替交互断言：`notify = Mock()`，但只 `assert r["notified"] is True`，不检查 `notify.send` 是否被调用 | 服务漏发通知却返回 `notified=True`（或发送了两次）时测试仍然绿；这就是"返回值断言抓不到交互缺陷"的典型 | 加 `notify.send.assert_called_once()`，并用 `call_args` 校验 `user_id` 与金额 `"16.50"`（兼容位置/关键字） |
| O5 | 裸 `Mock()` 不带 `spec`：`inv = Mock(); notify = Mock()` | 替身过于宽松：真实接口的签名/方法名变化（如 `send(user_id, text)` 变成三个参数）不会报错；Mock 越"万能"，越测不出真实差异 | 用 `Mock(spec=InventoryClient)` / `create_autospec`，或手写只实现被调方法的 Stub（本实验的 `StubInventory` / `StubNotify`） |
| O6 | 自证式断言：`notify.send.return_value = True` 后又 `assert notify.send("u1", "x") is True`（或断言自己设的 `side_effect` 抛了错） | 断言的是自己刚设的桩值，不是 `OrderService` 的行为；测试与实现脱钩，怎么写都会绿 | 让真实 `OrderService` 去调用依赖，再断言依赖的调用记录和业务返回值 |
| O7 | 把业务计算也 Mock 掉：为了"验证金额"把 `place_order` 的 `total` 直接固定成期望值（`return_value={"total": 16.5}`） | `total = qty * unit_price` 和 `"%.2f"` 格式化都没执行；R3 的"两位小数"缺陷（如文案显示 16.5 而不是 16.50）被掩盖 | 只在外部依赖边界用 Mock；金额乘法/格式化让真实代码执行，断言返回的 `total` 与文案里的 `"16.50"` |

## 3. 改法示范（改前 → 改后）

**改前**（被测对象是真的，但依赖裸 Mock、只断言返回值、没验交互）：

```python
inv = Mock()
inv.reserve.return_value = True
notify = Mock()
svc = OrderService(inv, notify)

r = svc.place_order("u9", "SKU-2", 3, 5.5)
assert r["notified"] is True          # 只盯返回值
```

问题：
- `inv.reserve` 传了什么、调了几次没验（O3）；
- `notify.send` 发没发、参数是什么没验（O4）；
- 裸 `Mock()` 没有 spec（O5）。

**改后**（只 Mock 外部依赖，断言返回值 + 交互）：

```python
from unittest.mock import Mock
from app.order.clients import InventoryClient, NotifyClient
from app.order.service import OrderService

inv = Mock(spec=InventoryClient)
inv.reserve.return_value = True
notify = Mock(spec=NotifyClient)
notify.send.return_value = True
svc = OrderService(inv, notify)

r = svc.place_order("u9", "SKU-2", 3, 5.5)

assert r == {"status": "created", "notified": True, "total": 16.5}

inv.reserve.assert_called_once()
args, kwargs = inv.reserve.call_args
sku = args[0] if args else kwargs.get("sku")
qty = args[1] if len(args) > 1 else kwargs.get("qty")
assert (sku, qty) == ("SKU-2", 3)

notify.send.assert_called_once()
args, kwargs = notify.send.call_args
user_id = args[0] if args else kwargs.get("user_id")
text = args[1] if len(args) > 1 else kwargs.get("text")
assert user_id == "u9"
assert "16.50" in text
```

对应工作副本 `tests/test_order_mock_work.py` 的思路；工作副本目前仍用 `Mock()`（未加 `spec`）和位置参数断言，AI 第 1 轮建议按上面的写法补 `spec` 与兼容位置/关键字的参数校验（见 `report.md` 第 6 节）。

## 4. 为什么"过度 Mock"特别危险

1. **它会制造假绿**：测试永远通过，看起来覆盖率很高，实际一行业务逻辑都没验证。
2. **它把"我以为的行为"写成了"代码的行为"**：Mock 的返回值和调用次数都是测试自己设的，
   断言它们只是在自我确认。
3. **它掩盖的正是最贵的一类缺陷**：漏发通知、发错对象、金额格式不对——
   这些在返回值上可能完全看不出来，却是 R4/R5 的核心要求。
4. **它让人误判集成策略**：如果把 B/C 都 Mock 掉，三策略的"缺陷最早暴露层级"就成了摆设；
   只有让被测逻辑和真实模块真正执行，比较才有意义。
