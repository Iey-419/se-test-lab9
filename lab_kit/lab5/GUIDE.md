# 实验五操作指南（规格先行 → 断言 → 失败归因）

> 适用目录：`D:\zzz\test\00`，实验目录：`D:\zzz\test\00\lab_kit\lab5`。
> 本指南**不替你运行**；所有命令都要在你自己的终端跑，结果填回 `report.md` 的 `【待填】`。
> 唯一事实来源：`lab_kit/lab5/openapi.json`。被测代码 `app/api.py` **不许改**。

## 0. 这次要动哪些文件

### 0.1 只读 / 必须读的文件

| 文件 | 用途 | 能不能改 |
|---|---|---|
| `lab5/openapi.json` | 唯一规格；事实表每一行都要能指回它 | **不能改** |
| `lab5/app/api.py` | 被测 Flask 服务；只启动，不改 | **不能改** |
| `lab5/README.md` | 本节流程与注意事项 | 不能改 |
| `lab5/report_template.md` | 报告骨架（已完成 `report.md`，不是它） | 不能改 |
| `lab5/pytest.ini` | `pythonpath = .`、`testpaths = tests` | 不能改 |
| `lab5/requirements.txt` | pytest / requests / flask 依赖 | 不能改 |
| `agent5.md` | 工作区约定、命令、坑 | 不能改 |
| `实验指导手册_V4.2.md` 第七章 | 实验五任务、评分、思考题 | 不能改 |
| `lab_kit/check_env.py` | 环境自检 | 不能改 |

### 0.2 这次新建 / 填写的产物

| 文件 | 状态 | 说明 |
|---|---|---|
| `lab5/facts.md` | 已建好 | 25 行事实表，每行有 openapi JSON 路径 |
| `lab5/tests/test_api.py` | 已写好 | 20 条用例；原 3 条骨架备份到 `tests/test_api.skeleton.bak` |
| `lab5/tests/test_api.skeleton.bak` | 已备份 | 原始骨架，**不参与 pytest 收集**；用于复跑基线 / 对照 |
| `lab5/attribution.md` | 已建模板 | 失败三分类归因表，结果待你跑完后填 |
| `lab5/report.md` | 已填非结果部分 | 所有 `【待填】` 都要你本人跑 / 核对后替换 |
| `lab5/GUIDE.md` | 本文件 | 操作步骤 |
| `lab5/run.log` | **待你生成** | 最终 `pytest -q` 原始输出，提交必交 |
| `lab5/baseline.log`、`case_failure.log`、`env_failure.log` | 可选 | 基线 / 用例问题 / 环境问题证据，生成后可在报告引用 |

> 关于 `agent5.md` 的“副本不改骨架”约定：作业评分又要求最终文件是 `tests/test_api.py`。
> 这里的折中处理是：**先备份原始 3 条骨架为 `tests/test_api.skeleton.bak`，再把完整 20 条写入 `tests/test_api.py`**。
> 如果你更想严格按 agent5 开发，可把 `test_api.py` 的内容另存为 `tests/test_api_work.py`，只在最后提交前复制回 `test_api.py`；
> 但**不要把两个文件同时放在 tests/ 下跑**，否则同一条测试会被收集两次，计数和失败数都会翻倍。

## 1. 准备环境（一次）

### 1.1 确认解释器和依赖

在包根目录 `D:\zzz\test\00`：

```powershell
.\venv\Scripts\python.exe -V
.\venv\Scripts\python.exe -m pip list | Select-String -Pattern "pytest|requests|Flask"
```

`lab5` 依赖是 `pytest>=8.0`、`requests>=2.31`、`flask>=3.0`。如果缺：

```powershell
.\venv\Scripts\python.exe -m pip install -r lab_kit\lab5\requirements.txt
```

### 1.2 自检

```powershell
.\venv\Scripts\python.exe lab_kit\check_env.py --no-ui
```

要求：**FAIL 0**。实验五用 flask，所以此时 flask 不应是 SKIP；如果报 5050 被占，先执行第 2 步把占用进程关掉。

把下面命令的原始输出填到 `report.md` §2：

```powershell
cd lab_kit\lab5
..\..\venv\Scripts\python.exe -V
..\..\venv\Scripts\python.exe -m pip list | Select-String -Pattern "pytest|coverage|requests|Flask"
..\..\venv\Scripts\python.exe ..\..\check_env.py --no-ui
```

> 注意：从 `lab5` 目录回包根目录是 `..\..\`，自检脚本路径是 `..\..\check_env.py`，不是 `..\..\..\`。

## 2. 启动被测服务（终端 A，保持不关）

```powershell
cd D:\zzz\test\00\lab_kit\lab5
..\..\venv\Scripts\python.exe app\api.py
```

看到：

```text
 * Serving Flask app 'api'
 * Running on http://127.0.0.1:5050
```

就绪。另开浏览器访问 `http://127.0.0.1:5050/api/products`，应看到 JSON。
**不要改端口**；5050 被占就关掉占用进程。之后所有 pytest 都必须在**终端 B**、在 `lab5` 目录里跑。

## 3. 先复跑基线（原始 3 条骨架）

原骨架已备份，但 `.bak` 不会被 pytest 自动收集。临时复制成 `.py` 跑，跑完删掉：

```powershell
cd D:\zzz\test\00\lab_kit\lab5
Copy-Item tests\test_api.skeleton.bak tests\test_api_baseline_tmp.py
..\..\venv\Scripts\python.exe -m pytest -q tests\test_api_baseline_tmp.py
Remove-Item tests\test_api_baseline_tmp.py
```

记录输出（预期是 3 条全绿；以你实际输出为准），把最后两三行贴进 `report.md` §3.1。
**若想留证据文件**，用第 5 步的 UTF-8 写文件写法，把上面的 pytest 换成写到 `baseline.log`。

基线结论：3 条只验了 200 / `total==len` / `state` / `E_NOT_FOUND`，没有 F17 的 `amount` 规则；全绿不等于测好。

## 4. 通读 `tests/test_api.py`（已写好 20 条）

先确认四个关键点，再跑：

1. 文件里的请求体只出现 `product_id`、`quantity`（F12 / F13）；
2. 响应断言只读 `total` / `items` / `id` / `name` / `price` / `stock` / `status` / `order_id` / `product_id` / `quantity` / `amount` / `state` / `code` / `message`；
3. 400 / 409 只断言 `code`，只有 404 详情断言 `message`（因为 400/409 在 openapi 里没有 schema）；
4. `test_create_order_amount_rounds_half_up` 的期望值是用 `Decimal` 按 F17 算的，不是用 Python `round()` 抄实现。

关键代码（TC-20）如下，位于 `tests/test_api.py` 末尾：

```python
def test_create_order_amount_rounds_half_up():
    # 依据 F17 / F08：单价 0.125 × 1 = 0.125，ROUND_HALF_UP 保留 2 位应为 0.13
    price = _get_price(4)
    r = _post_order(4, 1)
    assert r.status_code == 200
    order = r.json()
    _assert_order(order)
    expected = _expected_amount(price, 1)
    assert Decimal(str(order["amount"])) == expected, (
        "F17 规定 amount = 单价 × 数量，ROUND_HALF_UP 保留 2 位；"
        "单价 %s × 1 的规格值应为 %s，实际返回 %s" % (price, expected, order["amount"])
    )
```

其中期望值函数是：

```python
def _expected_amount(price, quantity):
    # F17：amount = 单价 × 数量，ROUND_HALF_UP 保留 2 位小数
    return (Decimal(str(price)) * quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
```

> 为什么不用 `round(price * quantity, 2)` 写期望？因为 Python 的 `round()` 默认是银行家舍入（half-even），
> `round(0.125, 2)` 会得 `0.12`，正好和本接口的缺陷相同；用它算期望会把缺陷“洗白”。规格要的是 `ROUND_HALF_UP`。

## 5. 跑最终 20 条并生成 `run.log`（终端 B）

### 5.1 直接跑（先看结果）

```powershell
cd D:\zzz\test\00\lab_kit\lab5
..\..\venv\Scripts\python.exe -m pytest -q tests\test_api.py
```

预期形态：**19 passed / 1 failed**，失败的是 `test_create_order_amount_rounds_half_up`，断言里应看到
`0.13` 与 `0.12` 的差异。**如果出现 20 passed**，说明期望值没按 F17 算或被测实现被改过，回查 `_expected_amount`。
**如果出现多条 failed**，先不要改 `app/`，按第 7 步三分类排查。

### 5.2 生成 UTF-8 的 `run.log`（推荐）

不要在 PowerShell 里用 `>` 直接重定向（容易写成 UTF-16）。用 Python 的子进程包装写入：

```powershell
cd D:\zzz\test\00\lab_kit\lab5
..\..\venv\Scripts\python.exe -c "import subprocess,sys; p=subprocess.run([sys.executable,'-m','pytest','-q','tests/test_api.py'],capture_output=True,text=True,encoding='utf-8',errors='replace'); out=p.stdout+p.stderr; open('run.log','w',encoding='utf-8').write(out); sys.stdout.write(out); raise SystemExit(p.returncode)"
```

> `raise SystemExit(p.returncode)` 会让命令以 1 结束，这是**因为有一条预期失败**，不是脚本坏了。
> `run.log` 已经写好；确认文件里包含 `19 passed`、`1 failed` 和 `test_create_order_amount_rounds_half_up` 的 traceback。

可选：生成基线日志（把输出文件名换掉即可）：

```powershell
..\..\venv\Scripts\python.exe -c "import subprocess,sys; p=subprocess.run([sys.executable,'-m','pytest','-q','tests/test_api_baseline_tmp.py'],capture_output=True,text=True,encoding='utf-8',errors='replace'); out=p.stdout+p.stderr; open('baseline.log','w',encoding='utf-8').write(out); sys.stdout.write(out)"
```

（前提是第 3 步的临时基线文件当时还在；如果已删，重新复制一次 `test_api.skeleton.bak` 跑，跑完再删。）

## 6. 填 `report.md` 的结果类字段

按顺序替换所有 `【待填】`：

1. §2：`python -V`、`pip list`、`check_env.py` 汇总行；
2. §3.1：基线输出最后两三行；
3. §3.3：A1 的期望 / 实际 / 归因 / 依据（用 `run.log` 的失败断言行）；
4. §3.6：20 条用例的“实测结果”列（通过 / 失败，失败写清实际值）；
5. §3.7：A1 / A2 / A3 三行（A2 / A3 按第 7 步做真实复现后填）；
6. §3.8：AI 表外字段审核表（按第 8 步第 2 / 3 轮实际输出填）；
7. §4：运行后的最终判断；
8. §5：实际卡点；
9. §6：AI 第 2、3 轮提示词、原始输出、改动、核对方式；
10. §7：自评分、A1–A5 自评；
11. 头部：实验用时、提交日期。

## 7. 真做一次“三分类”证据（不要编）

### A1 系统问题（已有）

`run.log` 里 TC-20 的失败就是 A1。填法示例：

- 现象：`POST /api/orders`（product_id=4, quantity=1）返回 `amount=0.12`；
- 期望：F17 规定 `0.125 × 1` 按 `ROUND_HALF_UP` 保留 2 位，应为 `0.13`；
- 分类：系统问题；
- 依据：`openapi.json` 的 `paths./api/orders.post.responses.200.description`（ROUND_HALF_UP）+ `run.log` 的 `assert 0.12 == 0.13` 失败行。

### A2 用例问题（真实复现一次）

临时建一个**故意写错路径**的小测试（不改 `tests/test_api.py`）：

```powershell
cd D:\zzz\test\00\lab_kit\lab5
@'
import requests

BASE = "http://127.0.0.1:5050"


def test_wrong_path_is_case_problem():
    # 故意少一个 s：openapi 写的是 /api/products/{pid}
    r = requests.get(BASE + "/api/product/999", timeout=5)
    assert r.status_code == 404
    assert r.json()["code"] == "E_NOT_FOUND"
'@ | Set-Content -Encoding UTF8 tests\test_case_problem_demo.py
..\..\venv\Scripts\python.exe -m pytest -q tests\test_case_problem_demo.py
Remove-Item tests\test_case_problem_demo.py
```

预期结果：状态码 404 通过，但 `r.json()` 报 `JSONDecodeError`（Flask 对未知路径返回 HTML，不是 `Error` JSON）。
把错误输出复制到 `attribution.md` / 报告 §3.7 的 A2 证据，分类写“用例问题”；正确路径 `/api/products/999` 返回 JSON 404 就是反证。
**跑完一定删掉这个临时文件**，否则它会进入你的最终 pytest 收集。

### A3 环境问题（真实复现一次）

1. 终端 A 按 `Ctrl+C` 停掉 `app/api.py`；
2. 终端 B 跑单条：

```powershell
cd D:\zzz\test\00\lab_kit\lab5
..\..\venv\Scripts\python.exe -m pytest -q tests\test_api.py::test_list_products_ok
```

预期：fixture 触发 `pytest.fail("被测服务未启动或 5050 不可达：...")`。把原始输出保存：

```powershell
..\..\venv\Scripts\python.exe -c "import subprocess,sys; p=subprocess.run([sys.executable,'-m','pytest','-q','tests/test_api.py::test_list_products_ok'],capture_output=True,text=True,encoding='utf-8',errors='replace'); out=p.stdout+p.stderr; open('env_failure.log','w',encoding='utf-8').write(out); sys.stdout.write(out)"
```

3. 终端 A 重新启动 `..\..\venv\Scripts\python.exe app\api.py`；
4. 再跑同一条，确认通过。分类写“环境问题”，证据是 `env_failure.log` 的不可达输出 + 重启后通过。

> A2 / A3 是为了证明你会区分“脚本 bug / 环境问题 / 接口 bug”，不是你最终 20 条用例要保留的失败。
> 最终 `run.log` 仍应只有 A1 那一条失败。

## 8. AI 留痕第 2、3 轮（可直接发给 AI）

### 第 2 轮：只依据事实表生成 / 审查

把 `facts.md` 全文贴进去，用这个提示词：

```text
你是接口测试工程师。下面是接口事实表（从 openapi 抽取）与被测服务地址。
请只依据事实表，检查 / 生成 pytest + requests 的接口测试，写入 tests/test_api.py。
要求：
1) 只允许使用事实表中出现的字段；事实表没有的字段，一律不得出现在断言或请求体里；
2) 每个用例断言：状态码 + 响应体关键字段 + 错误码（如有）；
3) 必须覆盖：正常、参数边界（quantity=1 与 99）、越界（0 与 100）、不存在资源（404）、业务冲突（下架商品、库存不足）；
4) 每条用例上方注释说明它依据事实表哪一行。

【事实表】
（粘贴 facts.md 全文）

【服务地址】
http://127.0.0.1:5050
```

重点看它有没有提出 `created_at`、`unit_price`、`total_amount`、`payment_status`、`coupon_code`、`remark`，
或给 400 / 409 断言 `message`。有就记到 §3.8 的表外字段审核表，并说明怎么删/改；没有也如实写“未发现”。

### 第 3 轮：对照（证明 A3 有什么用）

可以换一个**去掉事实表约束**的提示词，让它“按常见订单接口写测试”，或让它复盘上一轮：

```text
不要看事实表，按你对“订单接口”的常识，列出你会断言的响应字段和错误字段。
然后逐条和 facts.md 对照：哪些字段在 openapi 里根本不存在？
```

把两轮差异写进 §6 第 3 轮和 §3.8。这个对照就是“A3 约束的效果”的直接证据：不是 AI 不会写，而是没有事实表时它会补不存在的字段。

## 9. 提交前检查

```powershell
cd D:\zzz\test\00\lab_kit\lab5
..\..\venv\Scripts\python.exe -m pytest -q tests\test_api.py
Get-Content run.log -Encoding UTF8 | Select-Object -Last 8
```

- [ ] `run.log` 含 `test_create_order_amount_rounds_half_up` 的失败和 `0.13` / `0.12`；
- [ ] `facts.md` 25 行，每行来源可查；
- [ ] `attribution.md` 与 `report.md` §3.7 一致，A1/A2/A3 都有证据；
- [ ] `report.md` 所有 `【待填】` 已替换；
- [ ] `app/api.py` 未改（`git status` 或文件时间/哈希对照）；
- [ ] `tests/` 下没有 `test_case_problem_demo.py`、`test_api_baseline_tmp.py` 残留；
- [ ] 平台附件：`report.md` + `run.log` 必交（命名 `HW-LAB5_学号_姓名_report.md` / `..._run.log`）；其余文件按平台“最多 5 个附件”决定是否附，报告内已索引。

> 需要 Git 轨迹时（课程诚信四件套要求 ≥3 次），可分阶段提交：
> `git add -A && git commit -m "lab5: 建事实表 facts.md"` → 写测试后提交 → 跑出 run.log 后提交。
> 本次已完成的三次改动可作为提交点：① facts.md ② tests/test_api.py ③ attribution.md + report.md。
