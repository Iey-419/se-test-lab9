# 实验五 事实表（唯一事实来源：`lab_kit/lab5/openapi.json`）

> 口径：本表只记录 `openapi.json` 写出的**字段 / 参数 / 类型 / 必填 / 枚举 / 范围 / 错误码**。
> `来源` 列是 `openapi.json` 内的 JSON 路径（省略最外层 `#/`）；实现 `app/api.py` 不作为事实来源。
> 共 **25 行**（要求 ≥12 行）。`POST /api/_reset` 是测试专用复位口，不属于业务接口，不列入本表。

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

## 读表备注（不跨行推不出来的地方）

1. **F17 是本实验最容易被漏掉的一行**：舍入规则不在 `properties.amount` 的 `type` 里，而写在 200 响应的 `description` 和 `Order.properties.amount.description` 两处；两处都写的是 `ROUND_HALF_UP`。
2. **F04 / F19 / F20 / F21 的响应体没有 schema**：只在 `responses.*.description` 里点名错误码。因此测试只断言这些响应中的 `code` 等于描述中的值，**不**断言 `message` 文本（`message` 只在 F11 / F24 / F25 的 `Error` schema 里有定义）。
3. **F02 / F03 未标 `required`**：`GET /api/products` 的 200 响应 schema 没有 `required` 数组；`items[].*` 才由 `Product.required` 强制。测试按“200 响应应返回这两个顶层字段”检查，这是本实验的用例约定，不等于 openapi 强制。
4. **种子数据不在 openapi 里**：商品价格、库存是运行时数据，不是规格字段。用例用 `GET /api/products/{pid}` 取 `price`，再按 F17 计算期望 `amount`，不把硬编码价格当规格。
