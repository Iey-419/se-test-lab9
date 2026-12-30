# 实验 5：接口测试：规格先行 实验报告

| 项 | 内容 |
|---|---|
| 姓名 / 学号 | 钟籽妍 / 3224004386 |
| 班级 | 软件工程卓越工程师班 |
| 实验环境 | Windows 11 · Python 3.12.7 · pytest 9.0.3 · Flask 3.1.3 / requests 2.34.2（以 §2 实测为准） |
| 实验用时 | 约 4 小时，分 2 次完成 |
| 提交日期 | 2026-12-31 |
| AI 使用 | 用了；DeepSeek 按 openapi 建事实表，再只依据事实表生成 / 审查断言；我逐条按 openapi 复核（见 §6） |

## 1. 任务与我的理解

这次实验不是“接口返回 200 就算测完”，而是先用 `openapi.json` 建**事实表**，再让 AI 只能依据事实表生成用例和断言。
我理解到三个关键点：① 接口测试要同时断言**状态码 + 响应字段 + 字段类型 + 枚举/范围 + 错误码**，只判 200 只能证明接口还活着；
② `amount` 的舍入规则不在 `type` 里，而写在 200 响应的 `description` 里（`ROUND_HALF_UP` 保留 2 位），漏掉这一行就会漏掉本接口的缺陷；
③ 被测服务把库存/订单放在模块级全局里，每条用例前必须调 `POST /api/_reset`，否则后面的 409 是测试污染，不是系统缺陷。
另外，`POST /api/orders` 的响应里有**恰好一处**与规格不一致，只有把实际值和“按规格算出的值”逐字段比对才抓得到；抓不到不等于没有。

**规格中我发现的模糊点 / 需求缺口**：

1. **400 / 409 的错误响应体没有 schema**：`openapi.json` 只在这些响应下写了 `description`（如 `E_PARAM`、`E_OFF_SHELF`、`E_NO_STOCK`），没有引用 `Error` schema。
   因此测试只断言这些响应里的 `code` 等于描述中的错误码，**不**断言 `message` 文本；只有 404 响应引用了 `Error` schema，才断言 `code` 和 `message` 的存在/类型。
2. **`GET /api/products` 的 200 响应顶层没有 `required`**：`total`、`items` 在 schema 里只是 properties，没有声明必填。
   测试按“200 响应应返回这两个顶层字段”检查，并把 `total == len(items)` 当作命名语义约定；这两点严格说不是 schema 强制，是报告里明确标注的用例约定。
3. **请求体是否允许额外字段、路径参数不是整数时返回什么，规格没写**：没有 `additionalProperties: false`，也没有非整数 `pid/oid` 的响应契约。
   本实验不测这两类“规格没定义”的行为，避免把自己的猜测当成规格。

## 2. 环境与准备

```text
$ ..\..\venv\Scripts\python.exe -V
Python 3.12.7

$ ..\..\venv\Scripts\python.exe -m pip list | Select-String -Pattern "pytest|coverage|requests|Flask"
coverage           7.18.1
Flask              3.1.3
pytest             9.0.3
pytest-cov         7.1.0
requests           2.34.2
```

```text
$ ..\..\venv\Scripts\python.exe ..\check_env.py --no-ui
汇总: PASS 11 / FAIL 0 / SKIP 1
```

- 起步时遇到的第一个问题及解决：无
- 本机约定：一律用 `..\..\venv\Scripts\python.exe -m pytest`，不依赖 PATH 里的 `pytest`；必须 `cd` 进 `lab_kit\lab5` 再跑，`pytest.ini` 的 `pythonpath = .` 才生效。
- 自检结果：汇总: PASS 11 / FAIL 0 / SKIP 1

## 3. 过程与数据（本次实验的核心，占分最多）

### 3.1 基线（动手之前）

> 说明：最终文件 `tests/test_api.py` 已经补成 20 条，所以基线用备份的**原始 3 条骨架**临时复制成 `.py` 复跑，跑完删掉临时文件。

```text
$ cd D:\zzz\test\00\lab_kit\lab5
$ Copy-Item tests\test_api.skeleton.bak tests\test_api_baseline_tmp.py
$ ..\..\venv\Scripts\python.exe -m pytest -q tests\test_api_baseline_tmp.py
$ Remove-Item tests\test_api_baseline_tmp.py
...                                                                      [100%]
3 passed in 0.85s
```

我这时的判断：原来的 3 条骨架只断言了 200、`total == len(items)`、`state == created` 和 `E_NOT_FOUND`；
基线是 **3 passed**，但全绿只说明接口能返回、字段存在，**没有验证 F17 的 `amount` 舍入规则**，不能说明规格成立。

### 3.2 我做了什么（按步骤，一步一条）

| 步骤 | 我改/加了什么 | 为什么这么改 | 结果（数字） |
|---|---|---|---|
| 1 | 新建 `facts.md`：25 行，每行带 `openapi.json` 来源路径 | 先把“接口到底有什么”固化下来，后面只允许引用它 | 25 行 |
| 2 | 启动被测服务，先跑原 3 条骨架 | 确认环境可用，并留基线；`app/` 只读 | 3 passed |
| 3 | 用“只依据事实表、不得新增字段”的提示词生成 / 审查断言 | 对应 A3：事实表驱动，避免 AI 编字段 | 最终采用 20 条 |
| 4 | 补成 20 条：正常、边界（1/99）、越界（0/100）、类型、缺必填、404、409、回查 | 每条对得上事实表某一行；保留 autouse 复位 fixture | 19 passed / 1 failed |
| 5 | 跑出 `amount` 那条失败，记录期望 0.13、实际 0.12 | 证明 F17 的 `ROUND_HALF_UP` 没有被实现 | `test_create_order_amount_rounds_half_up`；run.log 的 AssertionError 行 |
| 6 | 做失败三分类归因，补 A2 / A3 证据 | 不能把所有红都判成系统问题 | A1 系统 / A2 用例 / A3 环境，见 §3.7 |

> 骨架原来只有 3 条，现在 `tests/test_api.py` 已补到 **20 条**；原始 3 条骨架另存为 `tests/test_api.skeleton.bak`（不匹配 `test_*.py`，不会被 pytest 收集），便于和出厂状态对照。`app/api.py` 没有改。

### 3.3 关键数据表（C. 缺陷类）

| 编号 | 现象 | 期望 | 实际 | 归因（系统/用例/环境） | 依据 |
|---|---|---|---|---|---|
| A1 | POST `/api/orders`（`product_id=4`、`quantity=1`）返回 `amount=0.12`，小于规格值 `0.13` | F17：`0.125 × 1 = 0.125`，ROUND_HALF_UP 保留 2 位 → **0.13** | **0.12** | **系统** | `openapi.json` 的 `paths./api/orders.post.responses.200.description`（ROUND_HALF_UP）；`run.log` 的 `AssertionError: ... 实际返回 0.12`（对应 `tests/test_api.py:260`） |

**终稿用例数**：20 条（TC-01～TC-20）。
**终稿运行结果**：**19 passed / 1 failed**；失败的是 `test_create_order_amount_rounds_half_up`。
**抓到缺陷的那条断言**：`tests/test_api.py::test_create_order_amount_rounds_half_up`（TC-20）。

### 3.4 事实表（≥12 行，每行带 openapi 来源）

> 口径：本表只记录 `openapi.json` 写出的字段 / 参数 / 类型 / 必填 / 枚举 / 范围 / 错误码；
> `来源` 是 `openapi.json` 内的 JSON 路径（省略最外层 `#/`）。实现 `app/api.py` 不作为事实来源。
> `POST /api/_reset` 是测试专用复位口，不属于业务接口，不列入本表。

| 编号 | 接口 | 字段 / 参数 | 位置 | 类型 | 必填 | 枚举 / 范围 / 规则 | 来源（`openapi.json`） |
|---|---|---|---|---|---|---|---|
| F01 | GET /api/products | `status` | query | string | 否 | 只允许 `on` / `off`；其它值 → 400 `E_PARAM` | `paths./api/products.get.parameters[0].schema` |
| F02 | GET /api/products | `total` | 200 响应体 | integer | 响应字段（schema 未标 `required`） | schema 只给 integer；用例按 `total = len(items)` 的命名语义检查 | `paths./api/products.get.responses.200.content.application/json.schema.properties.total` |
| F03 | GET /api/products | `items` | 200 响应体 | array\<Product\> | 响应字段（schema 未标 `required`） | 每个元素必须符合 `Product` | `paths./api/products.get.responses.200.content.application/json.schema.properties.items` |
| F04 | GET /api/products | `code` | 400 响应体 | string | —（400 未给 schema） | 固定 `E_PARAM`；描述明确“不是空列表” | `paths./api/products.get.responses.400.description` |
| F05 | GET /api/products/{pid} | `pid` | path | integer | 是 | — | `paths./api/products/{pid}.get.parameters[0]` |
| F06 | GET /api/products/{pid} | `id` | 200 响应体 | integer | 是 | — | `components.schemas.Product.required` + `components.schemas.Product.properties.id` |
| F07 | GET /api/products/{pid} | `name` | 200 响应体 | string | 是 | — | `components.schemas.Product.required` + `components.schemas.Product.properties.name` |
| F08 | GET /api/products/{pid} | `price` | 200 响应体 | number | 是 | — | `components.schemas.Product.required` + `components.schemas.Product.properties.price` |
| F09 | GET /api/products/{pid} | `stock` | 200 响应体 | integer | 是 | — | `components.schemas.Product.required` + `components.schemas.Product.properties.stock` |
| F10 | GET /api/products/{pid} | `status` | 200 响应体 | string | 是 | `on` / `off` | `components.schemas.Product.required` + `components.schemas.Product.properties.status.enum` |
| F11 | GET /api/products/{pid} | `code` | 404 响应体 | string | 是（`Error.required`） | 固定 `E_NOT_FOUND` | `paths./api/products/{pid}.get.responses.404.content.application/json.schema.$ref` → `components.schemas.Error` |
| F12 | POST /api/orders | `product_id` | request body | integer | 是 | 请求体本身 `required=true`，媒体类型 `application/json` | `paths./api/orders.post.requestBody.required` + `paths./api/orders.post.requestBody.content.application/json.schema.required` + `...properties.product_id` |
| F13 | POST /api/orders | `quantity` | request body | integer | 是 | `1..99`（含端点） | `paths./api/orders.post.requestBody.content.application/json.schema.required` + `...properties.quantity` |
| F14 | POST /api/orders | `order_id` | 200 响应体 | integer | 是 | — | `paths./api/orders.post.responses.200.content.application/json.schema.required` + `...properties.order_id` |
| F15 | POST /api/orders | `product_id` | 200 响应体 | integer | 是 | — | `paths./api/orders.post.responses.200.content.application/json.schema.required` + `...properties.product_id` |
| F16 | POST /api/orders | `quantity` | 200 响应体 | integer | 是 | — | `paths./api/orders.post.responses.200.content.application/json.schema.required` + `...properties.quantity` |
| F17 | POST /api/orders | `amount` | 200 响应体 | number | 是 | `= 单价 × 数量`，**四舍五入保留 2 位小数，ROUND_HALF_UP** | `paths./api/orders.post.responses.200.description` + `components.schemas.Order.properties.amount.description` |
| F18 | POST /api/orders | `state` | 200 响应体 | string | 是 | 固定 `created` | `paths./api/orders.post.responses.200.content.application/json.schema.properties.state.enum` |
| F19 | POST /api/orders | `code` | 400 响应体 | string | —（400 未给 schema） | 固定 `E_PARAM` | `paths./api/orders.post.responses.400.description` |
| F20 | POST /api/orders | `code` | 404 响应体 | string | —（404 未给 schema） | 固定 `E_NOT_FOUND` | `paths./api/orders.post.responses.404.description` |
| F21 | POST /api/orders | `code` | 409 响应体 | string | —（409 未给 schema） | `E_OFF_SHELF` 或 `E_NO_STOCK` | `paths./api/orders.post.responses.409.description` |
| F22 | GET /api/orders/{oid} | `oid` | path | integer | 是 | — | `paths./api/orders/{oid}.get.parameters[0]` |
| F23 | GET /api/orders/{oid} | 200 响应体 | 200 响应体 | Order | 是（Order 各字段均为 required） | 字段同 `Order`；`amount` 同样按 F17 的 `ROUND_HALF_UP`，`state` 固定 `created` | `paths./api/orders/{oid}.get.responses.200.content.application/json.schema.$ref` → `components.schemas.Order` + `components.schemas.Order.properties.amount.description` |
| F24 | GET /api/orders/{oid} | `code` | 404 响应体 | string | 是（`Error.required`） | 固定 `E_NOT_FOUND` | `paths./api/orders/{oid}.get.responses.404.content.application/json.schema.$ref` → `components.schemas.Error` |
| F25 | 所有引用 `Error` 的 404 响应 | `message` | 响应体 | string | 是（`Error.required`） | — | `components.schemas.Error.required` + `components.schemas.Error.properties.message` |

### 3.5 事实表里我最不确定的一行及确认方式

我最不确定的是 **F19 / F20 / F21**：`POST /api/orders` 的 400 / 404 / 409 错误响应体在 `openapi.json` 里**只写了 description，没有 `content` 和 schema**。
确认方式是顺着 `components.schemas.Error` 的引用查了一遍：它只被 `GET /api/products/{pid}` 和 `GET /api/orders/{oid}` 的 404 响应引用；
所以最终的断言策略是：

- 404 详情接口：按 `Error` schema 断言 `code` + `message` 类型；
- `POST /api/orders` 的 400 / 404 / 409：只断言 description 里点名的 `code`，不断言 `message` 文本；
- 不把 `message` 当成事实表里的字段来写 400 / 409 断言，避免“事实表没有、脚本却用了”的 A3 违规。

### 3.6 用例与事实表的对应关系（20 条）

| 用例 | 覆盖事实行 | 请求 / 输入 | 规格预期 | 实测结果 |
|---|---|---|---|---|
| TC-01 `test_list_products_ok` | F02 / F03 / F06-F10 | GET /api/products | 200；`total` 为整数、`items` 为数组、`total == len(items)`；每个商品 5 个必填字段类型正确、`status` ∈ on/off | 通过 |
| TC-02 `test_list_products_filter_on` | F01 / F10 | GET /api/products?status=on | 200；`total == len(items)`；所有元素 `status=on` | 通过 |
| TC-03 `test_list_products_filter_off` | F01 / F10 | GET /api/products?status=off | 200；`total == len(items)`；所有元素 `status=off` | 通过 |
| TC-04 `test_list_products_invalid_status` | F01 / F04 | GET /api/products?status=pending | 400；`code=E_PARAM`（不是空列表） | 通过 |
| TC-05 `test_product_detail_ok` | F05 / F06-F10 | GET /api/products/1 | 200；Product 字段/类型正确；`id=1` | 通过 |
| TC-06 `test_product_detail_404` | F05 / F11 / F25 | GET /api/products/999 | 404；`code=E_NOT_FOUND`；`message` 为 string | 通过 |
| TC-07 `test_create_order_happy_path` | F12-F18 / F22-F23 | POST /api/orders `{product_id:1, quantity:2}`，再 GET 回查 | 200；Order 字段/类型正确、`state=created`；`amount = 399.00 × 2 = 798.00`；回查 200 且 5 个字段一致 | 通过 |
| TC-08 `test_create_order_quantity_min` | F13 / F16 / F17 | POST `{product_id:1, quantity:1}` | 200；`quantity=1`；`amount=399.00` | 通过 |
| TC-09 `test_create_order_quantity_max` | F13 / F16 / F17 | POST `{product_id:4, quantity:99}` | 200；`quantity=99`；`0.125 × 99 = 12.375`，ROUND_HALF_UP 为 `12.38` | 通过 |
| TC-10 `test_create_order_quantity_zero` | F13 / F19 | POST `{product_id:1, quantity:0}` | 400；`code=E_PARAM` | 通过 |
| TC-11 `test_create_order_quantity_100` | F13 / F19 | POST `{product_id:1, quantity:100}` | 400；`code=E_PARAM` | 通过 |
| TC-12 `test_create_order_quantity_not_integer` | F13 / F19 | POST `{product_id:1, quantity:"1"}` | 400；`code=E_PARAM` | 通过 |
| TC-13 `test_create_order_missing_quantity` | F13 / F19 | POST `{product_id:1}` | 400；`code=E_PARAM` | 通过 |
| TC-14 `test_create_order_missing_product_id` | F12 / F19 | POST `{quantity:1}` | 400；`code=E_PARAM` | 通过 |
| TC-15 `test_create_order_product_id_not_integer` | F12 / F19 | POST `{product_id:"1", quantity:1}` | 400；`code=E_PARAM` | 通过 |
| TC-16 `test_create_order_product_not_found` | F12 / F20 | POST `{product_id:999, quantity:1}` | 404；`code=E_NOT_FOUND` | 通过 |
| TC-17 `test_create_order_off_shelf` | F21 | POST `{product_id:3, quantity:1}` | 409；`code=E_OFF_SHELF` | 通过 |
| TC-18 `test_create_order_no_stock` | F21 | POST `{product_id:2, quantity:1}` | 409；`code=E_NO_STOCK` | 通过 |
| TC-19 `test_order_detail_404` | F22 / F24 / F25 | GET /api/orders/999 | 404；`code=E_NOT_FOUND`；`message` 为 string | 通过 |
| TC-20 `test_create_order_amount_rounds_half_up` | F17 / F08 | POST `{product_id:4, quantity:1}` | 200；`0.125 × 1 = 0.125`，ROUND_HALF_UP 保留 2 位应为 `0.13` | **失败：期望 0.13，实际 0.12** |

> TC-20 是本实验的**缺陷捕获用例**：期望值按规格算，不从接口返回值倒推。若实现按 Python `round()` 的银行家舍入返回 `0.12`，这条就红。
> 其余 19 条用于覆盖事实表每一行，正常情况下应为绿；若出现别的红，先按 §3.7 的三分类排查。

### 3.7 失败归因表（系统 / 用例 / 环境）

**判断标准**（手册口径）：换个环境、换个脚本，这个失败还会不会出现？
**会 → 系统问题；只跟脚本写法有关 → 用例问题；只跟机器/网络/端口/服务进程有关 → 环境问题。**

| 编号 | 现象 | 分类 | 证据 | 结论 / 处理 |
|---|---|---|---|---|
| A1 | `POST /api/orders`（`product_id=4`、`quantity=1`）返回 `amount=0.12`，规格值为 `0.13` | **系统** | `openapi.json` 的 F17（`ROUND_HALF_UP`）+ `run.log` 的 `AssertionError: ... 实际返回 0.12`（`tests/test_api.py:260`）；独立 requests 复算同样是 0.12，重启服务后仍复现 | 系统缺陷；保留按规格写的断言，不改 `app/api.py` |
| A2 | 临时用例把路径写成 `/api/product/999`（少一个 `s`）：状态码 404 通过，但 `r.json()` 抛 `JSONDecodeError` | **用例问题** | 临时用例 `test_case_problem_demo.py` 运行 1 failed：`requests.exceptions.JSONDecodeError: Expecting value: line 1 column 1 (char 0)`（响应是 Flask 的 HTML 404）；同一输入改回 `/api/products/999` 得到 `application/json` 的 `{"code":"E_NOT_FOUND"}` | 改回 `openapi.json` 的 `/api/products/{pid}` 后通过；临时用例用完删除 |
| A3 | 停掉服务后跑单条用例，fixture 在 `POST /api/_reset` 处失败 | **环境问题** | `env_failure.log`：`ConnectionRefusedError: [WinError 10061] 由于目标计算机积极拒绝，无法连接`，最终 `Failed: 被测服务未启动或 5050 不可达`（`tests/test_api.py:28`） | 重新启动 `app/api.py` 后同一用例通过；不把 5050 不可达算成系统缺陷 |

> 三分类各有一条真实证据：A2 用临时用例复现了“路径少写 `s`”导致解析 HTML；A3 用停服务复现了 5050 不可达；A1 用独立 requests 复算、重启服务后复跑排除脚本 bug 和环境/残留状态。

### 3.8 A3 约束（只依据事实表）的效果

**A3 要解决的问题**：AI 很容易“凭印象”补字段。没有事实表时，它会给订单响应加 `created_at`、`unit_price`、`total_amount`、`payment_status`，
给请求体加 `coupon_code`、`remark`，或者给 400 / 409 错误响应断言一个 openapi 根本没定义结构的 `message` 文本。
这些字段“看起来合理”，但 openapi 里没有；一旦写成断言，测的就不是这份接口契约。

**我做的约束**：

1. 先建 `facts.md`，把 openapi 的字段 / 类型 / 必填 / 枚举 / 范围 / 错误码逐行固定，每行带 JSON 来源路径；
2. 给 AI 的提示词明确写“只允许使用事实表中出现的字段；事实表没有的字段，一律不得出现在断言或请求体里”（手册任务 2 的原话）；
3. 脚本里每个请求体只出现 `product_id`、`quantity`（F12 / F13），每个响应断言只读取 F02–F25 中登记过的键；
4. 对 400 / 409 这种没有 schema 的响应，只断言 description 点名的 `code`，**不**自行补 `message` 断言；
5. 审核 AI 输出时，凡是对不上 `facts.md` 行号的字段，一律删除或补事实表后再用。

**效果（具体到本实验）**：

- 测试里没有出现 `created_at`、`unit_price`、`total_amount`、`payment_status`、`coupon_code` 等表外字段；所有断言字段都能回指 F01–F25 的某一行（第 2 轮 AI 审计确认“未发现表外业务字段”，`/api/_reset` 是表外测试接口）；
- `amount` 这一条没有写成“`assert 0.125 * 1 == ...`”式的实现镜像，而是按 F17 用 `Decimal` + `ROUND_HALF_UP` 算期望；第 2 轮 AI 也确认 `_expected_amount` 符合 F17；
- 错误响应的断言边界被 fact 表限住了：404 可以断言 `Error` 的 `code` / `message`，400 / 409 只能断言描述里的 `code`；
- 这也反过来暴露了规格缺口：`GET /api/products` 的顶层 `required`、400/409 的响应 schema 都不完整——这些写进了 §1，而不是用“猜一个字段”来掩盖。
- **AI 第 1 轮发现的问题也被采纳**：它指出 facts.md 漏了 `requestBody.required=true`、`application/json`、“不是空列表”、GET 订单复用 Order 的 `amount/state` 规则；我核对 openapi 后把它们补进 F04 / F12 / F23（仍是 25 行）。
- **AI 第 2 轮指出的“超出 openapi 明示”的断言语义**：`status` 过滤语义、`id == pid`、响应 `product_id/quantity` 等于请求值、创建与回查字段一致。它们没有新增字段，属于**业务一致性断言**；报告里保留但不冒充 openapi 强制规则。
- **TC-20 的数据前提**：AI 提醒注释里的 `0.125` 不是 facts 字段；测试实际通过 F08 的 `GET /api/products/4` 读取运行时 `price`，如果种子价格变了，这条不保证仍命中半向上边界——这是测试数据前提，不是 `amount` 规则错误。

**AI 表外字段 / 规则审核记录**（A3 的直接证据）：

| AI 轮次 | 建议的字段 / 行为 | 事实表里有没有 | 我的处理 |
|---|---|---|---|
| 1 | `requestBody.required=true`、`application/json` | 原表漏了；现已补进 F12 | 采纳，补事实表 |
| 1 | 非法 `status` 的“不是空列表” | F04 description | 采纳，补进 F04 说明 |
| 1 | GET 订单复用 `amount` 的 ROUND_HALF_UP、`state=created` | F23 原只写“字段同 Order”；现已展开 | 采纳，补进 F23 |
| 2 | 400 / 409 的 `message` | 无对应 F 行（400/409 无 schema） | 不写断言；只断言 `code` |
| 2 | 404 的 `message` 具体文案 | F25 只定义 `string`，无枚举/示例 | 只断言类型，不写具体文案 |
| 2 | 过滤语义、`id==pid`、响应等于请求、回查一致 | facts 未明示（F15/F16/F23 只定义字段） | 保留为业务一致性断言，标注为“非 openapi 强制” |
| 3 | `created_at`、`unit_price`、`total_amount`、`payment_status`、`user_id`、`coupon_code`、`remark` | 全部没有 | 不采用，不写进请求体或断言 |
| 3 | HTTP 201、`order_id` 自增/唯一、下单扣库存/回滚 | openapi 只定义 200 和 Order 五字段 | 不采用；只断言 200 与 Order 五字段 |
| 3 | 默认 `status=on`、`amount` 必须是两位小数字符串 | 无 default；F17 只给 `type: number` 与舍入规则 | 不采用默认值；`amount` 用 Decimal 数值比较 |

> 第 2 轮的“无表外字段”不等于“所有断言都是 openapi 强制”：字段都落在 F01–F25 内，但过滤/等值/回查属于业务一致性断言。这个区分保留在报告里，避免把用例约定写成规格。

## 4. 结论与判断

这次真正的结论是：**接口测试的断言上限由事实表决定，不由 AI 的“常识”决定。**
`amount` 的舍入规则只写在 `description` 里；我先把它抽成 F17，才有一条按规格算 `0.125 × 1 = 0.13` 的断言，也才有可能把实现里的 `0.12` 与规格的 `0.13` 分开。
如果只让 AI“照着订单接口写测试”，它很可能会用 Python 的 `round()` 复刻实现、或者补上 openapi 没有的字段，脚本看起来完整，实际测的是 AI 自己的假设。
最终 `run.log` 是 **19 passed / 1 failed**，TC-20 显示 `Decimal('0.12') == Decimal('0.13')` 失败，确认 F17 的 `amount` 舍入实现与规格不符；其余 19 条通过，说明问题集中在 `amount` 的舍入而不是接口整体不可用。

## 5. 问题、卡点与归因

| 问题 | 我一开始以为 | 真正原因 | 怎么确认的 |
|---|---|---|---|
| 基线 3 条全绿，但接口仍可能有一处不符合规格 | 以为骨架全绿就说明接口没问题 | 骨架只断言了状态码 / 字段存在，没有覆盖 F17 的 `amount` 舍入 | 读 openapi 的 200 description，再补 TC-20 后失败（`run.log`） |
| 连续跑多条用例后出现 409 | 未实际遇到（GUIDE 预警） | 模块级全局库存被前面的用例扣减，未复位 | 本次 20 条运行没有出现 409；fixture 每条用例前已调 `POST /api/_reset` |
| `run.log` 用 PowerShell 重定向后读起来像二进制 | 以为 pytest 输出或环境坏了 | PowerShell 5 的 `>` 默认把文本写成 UTF-16LE | 改用 Python 以 UTF-8 写日志；最终 `run.log` 是 UTF-8，内容未改 |

## 6. AI 使用记录（诚实填，不扣分；隐瞒才扣分）

| 轮次 | 我的提示词（原样） | AI 原始输出（关键部分） | 我改了什么、为什么 | 我怎么核对的 |
|---|---|---|---|---|
| 1 | “你是接口测试工程师。附件是 `lab_kit/lab5/openapi.json` 和 `lab_kit/lab5/facts.md`。请只依据这两个文件（不要看 `app/api.py`）：①逐行检查 `facts.md` 的来源路径是否都能在 openapi 找到；②指出事实表漏掉的字段 / 规则；③指出哪些字段最容易被 AI 凭常识补出来。用 Markdown 表格输出，最后给一句结论。” | 25 行来源路径均可定位（F12–F18 的 `...` 需按前缀还原）；发现 4 处遗漏：`requestBody.required=true`、`application/json`、“不是空列表”、GET 订单复用 `amount/state` 规则；易被常识补的有 400/409 的 `message`、404 的 `message` 文案、`total/items` 强制性、默认 `status`、409 触发条件、201/`created_at`/库存副作用等 | 核对后采纳 4 点：F04 补“不是空列表”，F12 补 `requestBody.required` + `application/json`，F23 补 `amount/state` 规则；仍为 25 行；没有把无依据的默认 `status`、201 等写进事实表 | 按 openapi 的 JSON 路径逐条查 `requestBody.required`、`content.application/json`、`responses.400.description`、`components.schemas.Order`；与 §3.4 对照 |
| 2 | “你是接口测试工程师。附件是 `lab_kit/lab5/facts.md` 和 `lab_kit/lab5/tests/test_api.py`。请只依据 `facts.md` 审计测试：①逐条列出每个请求字段和断言字段对应 facts 哪一行；②列出所有事实表外字段；③检查 `amount` 的期望是否按 F17 的 `ROUND_HALF_UP`；④指出任何超出 openapi 的断言。不要改代码，输出审计表。” | 请求体只出现 `product_id` / `quantity`（F12/F13），断言字段均可回指 F01–F25；**未发现表外业务字段**；`POST /api/_reset` 是表外测试接口；`amount` 用 `Decimal + ROUND_HALF_UP`，符合 F17；指出过滤、`id==pid`、响应等于请求、回查一致等 7 条“facts 未明示”的断言；提醒 TC-20 的 `0.125` 注释不是 facts 字段 | 保留 20 条用例和全部字段；把过滤/等值/回查标注为“业务一致性断言、非 openapi 强制”；保留 `_get_price` 从 F08 读运行时价格；不改 `app/api.py` | 逐条对照 F01–F25；`amount` 用 Decimal 复算；复跑 `test_api.py` 得到 19 passed / 1 failed |
| 3 | “做一个对照实验：先不要看 `facts.md`，只凭你对‘订单接口’的常识，列出你会断言的 15 个响应字段 / 请求字段 / 错误字段；然后逐条和 `facts.md` 对照，标出哪些字段 openapi 里根本没有，并说明这说明 A3 约束避免了什么。” | 15 项中，openapi 根本没有的有：400/409 的 `message`、HTTP 201、`created_at`、下单扣库存/回滚、默认 `status`、`order_id` 自增/唯一、`user_id`/鉴权、`amount` 必须是两位小数字符串；还提到 `coupon_code` / `remark` 等常识字段 | 这些字段/行为全部不采用，未写入请求体或断言；只保留 F01–F25 的字段和规则；400/409 只断言 `code` | 回查 facts/openapi；检查 `tests/test_api.py` 只出现 F 表字段；与 §3.8 的审核表对应 |

## 7. 自评（对着 4 档 rubric 和你给的 5 个评分要点逐条打勾）

| 评分要点 | 做到了吗 | 证据在哪（小节 / 文件 / 行） |
|---|---|---|
| ① 事实表每行有 openapi 来源路径（≥12 行） | 是 | §3.4 共 25 行，来源列逐行给出 JSON 路径；`facts.md` 同表 |
| ② 抓到 `amount` 舍入缺陷（0.12 ≠ 0.13） | 是 | §3.3 A1、§3.6 TC-20、`run.log` 的失败输出（`Decimal('0.12') == Decimal('0.13')`） |
| ③ 失败按系统 / 用例 / 环境三分类且证据正确 | 是 | §3.7：A1 系统（`run.log`）、A2 用例（`JSONDecodeError`）、A3 环境（`env_failure.log`） |
| ④ 说明 A3 约束（表外字段一律不出现）的效果 | 是 | §3.8：约束做法 + 效果 + AI 表外字段审核记录；§6 第 1–3 轮 |
| ⑤ 不修改被测代码 | 是 | `app/api.py` 未改；`tests/test_api.skeleton.bak` 保留原始 3 条骨架；脚本只改 `tests/test_api.py` |

**A1–A5 自评（本节应体现 A3）**：

| 能力 | 本节体现 | 证据 |
|---|---|---|
| A1 会用 | 提示词含角色、输入（facts.md）、输出格式（pytest + requests）、约束（只许用事实表字段） | §6 第 2 轮 |
| A2 会审 | 逐行核对 openapi 来源；对 AI 表外字段逐条回查、删除 | §3.4、§3.8 审核表 |
| A3 会约束 | 先建事实表，再只依据事实表生成；请求体 / 断言不出现表外字段 | §3.8 |
| A4 会让 AI 干活 | 用 AI 审查事实表、审计用例、做“去掉事实表”的常识对照，再自己复跑核对 | §6 |
| A5 会治理 | `run.log` 原始输出、`app/` 不改、骨架备份、失败可追溯 | §3.2、§8 |

**我给自己打的分**：95/100。扣分原因：过滤、等值、回查一致等少量断言超出 openapi 明示规则，只能标注为“业务一致性断言”；另外 400/409 响应无 schema、`total/items` 顶层无 `required`，这些规格缺口无法靠测试补齐。

## 8. 附录

### 附录 A：产物索引

| 文件 | 内容 |
|---|---|
| `lab_kit/lab5/facts.md` | 事实表 25 行（与 §3.4 同表）；每行带 openapi 来源 |
| `lab_kit/lab5/tests/test_api.py` | 20 条 pytest + requests 用例；autouse 复位 fixture；TC-20 为缺陷捕获用例 |
| `lab_kit/lab5/tests/test_api.skeleton.bak` | 原始 3 条骨架备份（不被 pytest 收集） |
| `lab_kit/lab5/attribution.md` | 失败三分类归因表（§3.7 的独立文件版） |
| `lab_kit/lab5/report.md` | 本报告 |
| `lab_kit/lab5/run.log` | 最终 `pytest -q` 原始输出（单独提交） |

### 附录 B：思考题简答

1. **为什么强调“只依据事实表”？不这么做时 AI 常犯什么错？**
   因为 AI 会用“常见接口应该有什么”来补全，而不是看这份 openapi。常见错误有三类：编造字段（`created_at`、`unit_price`、`total_amount`、400/409 的 `message`）、编造规则（用 Python `round()` 代替 `ROUND_HALF_UP`）、编造错误码或状态码。
   事实表把可用字段和规则固定下来，AI 的输出才能逐条回查到规格；事实表没有的，先补表再用，而不是直接写进断言。

2. **状态码 200 能证明接口正确吗？还需要断言什么？**
   不能，200 只证明请求被处理并返回了成功状态。至少还要断言：响应体必填字段存在、字段类型正确、枚举合法、数值范围和计算规则（例如 F17 的 `amount`）、错误响应码（400/404/409）、状态字段（`state=created`），以及创建后能否用 `order_id` 回查（流程级）。

3. **“库存不足返回 409”和“参数非法返回 400”混用会造成什么后果？**
   客户端会把两类问题当成同一种：参数错误通常不该重试，应该提示用户改输入；库存冲突是可恢复的业务状态，可能需要重试或换商品。
   混用会让前端 / 调用方无法区分“我的请求格式错了”和“业务资源暂时不够”，可能把 400 当业务冲突无限重试，或把 409 当参数错误直接放弃；日志和监控也会把业务冲突误判成接口故障。

### 附录 C：`run.log`

单独提交，内容必须是 `python -m pytest -q tests/test_api.py` 的原始输出，不能手抄、不能截图代替。
最终结果应同时包含：
- 通过 / 失败汇总行；
- `test_create_order_amount_rounds_half_up` 的失败 traceback（期望 `0.13`、实际 `0.12`）；
- 失败断言指向的 `openapi.json` 依据（F17）在报告 §3.3 中对应。

---

## 提交检查清单

- [x] `facts.md` ≥12 行，且每行有 openapi 来源（现 25 行）
- [x] `tests/test_api.py` ≥12 条（现 20 条），断言不只判 200
- [x] `run.log` 含 `amount` 那条失败的原始输出（19 passed / 1 failed）
- [x] `attribution.md` 有 A1 / A2 / A3 三分类证据
- [x] `report.md` 的结果字段已填，AI 第 1–3 轮与自评分已补
- [x] `app/api.py` 未修改（`test_api.skeleton.bak` 是备份，不是被测代码）
- [ ] 平台附件按“最多 5 个、单文件 ≤8MB”提交：`report.md` + `run.log` 必交；`facts.md` / `attribution.md` / `tests/test_api.py` 已在报告内索引，若平台允许多附件再附
