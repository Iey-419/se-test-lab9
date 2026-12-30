# 实验五 失败归因表（系统 / 用例 / 环境）

> 本文件是 `report.md` §3.7 的独立版本，`report.md` 中也已嵌入同表。
> **判断标准**：换个环境、换个脚本，这个失败还会不会出现？
> - 会 → **系统问题**（被测实现不符规格）
> - 只跟脚本写法有关 → **用例问题**（请求路径 / 期望值 / 断言写错）
> - 只跟机器、网络、端口、服务进程有关 → **环境问题**（服务未启动 / 端口被占 / 连接被拒）
>
> 三分类各至少一条真实证据；证据要能指到 `openapi.json` 的条款或命令的原始输出，不要只写结论。

## 1. 归因表（最终填写）

| 编号 | 现象 | 分类 | 证据（规格条款 + 原始输出位置） | 结论 / 处理 |
|---|---|---|---|---|
| A1 | `POST /api/orders`（`product_id=4`、`quantity=1`）返回 `amount=0.12`，规格值为 `0.13` | **系统** | F17 的 `ROUND_HALF_UP` 条款 + `run.log` 的 `AssertionError: ... 实际返回 0.12`（`tests/test_api.py:260`） | 系统缺陷；保留按规格写的断言，不改被测代码 |
| A2 | 临时用例路径写成 `/api/product/999`（少一个 `s`）：状态码 404 通过，但 `r.json()` 抛 `JSONDecodeError` | **用例问题** | 临时用例 `test_case_problem_demo.py` 运行 1 failed：`requests.exceptions.JSONDecodeError: Expecting value: line 1 column 1 (char 0)`；正确路径 `/api/products/999` 返回 `application/json` 的 `{"code":"E_NOT_FOUND"}` | 改回 openapi 的 `/api/products/{pid}` 后通过；临时用例用完删除 |
| A3 | 停掉服务后跑单条用例，fixture 在 `POST /api/_reset` 处失败 | **环境问题** | `env_failure.log`：`ConnectionRefusedError: [WinError 10061] ...`，最终 `Failed: 被测服务未启动或 5050 不可达`（`tests/test_api.py:28`） | 重新启动 `app/api.py` 后同一用例通过 |

## 2. 分类判断标准（可复核）

| 分类 | 判断问题 | 常见反例 |
|---|---|---|
| 系统问题 | 换一个独立脚本、重启服务后，同一输入仍按规格算不出应得结果？ | 断言按 openapi 算，换成手工 Decimal 计算仍不符 |
| 用例问题 | 把请求路径 / 输入 / 期望值改对后，同一接口就正常？ | 路径少了 `/api`、把 404 的 `E_NOT_FOUND` 写成别的码、把正常值算错 |
| 环境问题 | 服务启动 / 端口空闲后，同一脚本就通过？ | 5050 未监听、连接被拒、上一次服务没关 |

## 3. A1 排除“脚本 bug vs 接口 bug”的记录

| 检查 | 做法 | 结果 |
|---|---|---|
| 换独立计算 | 用 `decimal.Decimal` + `ROUND_HALF_UP` 手工算 `0.125 × 1` | 0.125 保留 2 位 → **0.13** |
| 换独立请求 | 用单独的 `requests` 脚本再下一次单 | 仍返回 **0.12** |
| 排除残留状态 | 重启 `app/api.py` 后只跑这一条 / 重新下单 | 仍返回 **0.12** |
| 排除脚本写错 | 检查请求体只有 `product_id` / `quantity`，断言期望按 F17 计算 | 请求体与 expected 均按 facts.md；其余 19 条通过，说明不是测试框架或数据构造问题 |

## 4. 本轮最终结论

- A1 分类：**系统问题**
- A2 分类：**用例问题**
- A3 分类：**环境问题**
- 是否修改被测代码：**否**
