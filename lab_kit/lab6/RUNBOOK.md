# 实验 6 操作步骤（RUNBOOK，不提交）

> 只压 `127.0.0.1:5001`。不要改 `app/server.py`、`load.py`、`README.md`、`report_template.md`。
> 结果类数字全部来自 `run.log` 与 `raw/*.csv`；`report.md`、`test_plan.md`、`results.md` 里已经留好 `【待填】`。
> 命令都在 **`D:\zzz\test\00\lab_kit\lab6`** 下执行。使用 `..\..\venv\Scripts\python.exe`，不要用系统 `python`。

## 0. 本实验用到的文件

| 文件 | 角色 | 能不能改 |
|---|---|---|
| `agent5.md` | 工作区操作手册 | 读，不改 |
| `实验指导手册_V4.2.md` 第八章 | 实验 6 总纲 | 读，不改 |
| `lab_kit/lab6/README.md` | 实验 6 任务包说明 | 读，不改 |
| `lab_kit/lab6/app/server.py` | 被测服务（5001） | **不改** |
| `lab_kit/lab6/load.py` | 压测器 | **不改** |
| `lab_kit/lab6/report_template.md` | 报告模板 | 读，不改 |
| `report.md` / `test_plan.md` / `results.md` | 要交的文档 | 新建、填写 |
| `raw/*.csv` | 压测原始明细 | 新建、**不编辑** |
| `run.log` | 原始输出日志（UTF-8） | 由 `runlog.py` 生成、**不手改** |
| `runlog.py` / `preflight.py` / `verify_raw.py` / `sample_cpu.ps1` | 本实验的辅助工具 | 新建，可选但建议用 |

## 1. 开两个终端，启动被测服务

终端 A（服务端）：

```powershell
cd D:\zzz\test\00\lab_kit\lab6
..\..\venv\Scripts\python.exe app\server.py
```

应输出：

```text
serving at http://127.0.0.1:5001
```

**保持终端 A 开着，不要关；四轮都跑在同一个服务进程上。** 端口被占用时先找占用进程，不要把 5001 改成别的端口。

终端 B（压测 + 日志）也先 `cd` 到同一目录：

```powershell
cd D:\zzz\test\00\lab_kit\lab6
```

## 2. 建立 run.log，记录环境

在终端 B 依次执行（`--reset` 只在开始时执行一次，之后都是追加）：

```powershell
..\..\venv\Scripts\python.exe runlog.py --reset -V
..\..\venv\Scripts\python.exe runlog.py -m pip list
..\..\venv\Scripts\python.exe runlog.py ..\check_env.py --no-ui
```

把 `check_env` 的汇总行贴到 `report.md` §2 的 `【待填】`。要求 `FAIL 0`；SKIP 按实际保留（lab6 之前 Flask 应已 PASS，Playwright 本实验不需要）。

> 注意：`runlog.py` 会自动切到 `lab_kit\lab6`，所以 `..\check_env.py` 指向 `lab_kit\check_env.py`。

## 3. 预检：对照词 + 单请求延迟

终端 B：

```powershell
..\..\venv\Scripts\python.exe runlog.py preflight.py
```

输出分两段：

1. `kw=item-0001 / item / zzzz` 的 `total`、`items`、`body_bytes`；
2. `/api/products`、`/api/search?kw=item-0001`、`/api/search?kw=zzzz` 的单请求平均/中位/P90，以及“单连接理论 QPS”。

把结果填到：

- `test_plan.md` §3.1、§5；
- `results.md` §1；
- `report.md` §3.1 和 §3.2 第 3 步。

> 确认 `item-0001` 命中数 > 0，`zzzz` 命中数为 0；`item` 不能当“有命中”的对照。如果 `item-0001` 命中数不是手册示例的 208，以你实测为准。
>
> **口径提醒**：`preflight.py` 的 `urllib` 每次新建 TCP 连接，测到的是冷连接延迟；本次 R1 的 keep-alive 中位只有 1.0ms，R1 实测 4456.94 TPS 已经远超“5 × 66.7”。所以 preflight 的 66.7 QPS 不能当容量上限，只能当量级参考；报告中已记录这个回看（`report.md` §3.1/§5）。

## 4. 四轮压测（每轮 60 秒）

> **本次实测踩坑（2026-12-30）**：`runlog.py` 只在命令**结束后**才写 `run.log`，所以不要等 `run.log` 出现再采样。第一次 R1 的 CPU 采样就是在压测结束后 8 秒才开始的，`raw/cpu_r1.csv` 全 0（无效）；后来重跑了 R1，并在压测进行中采样，当前 `raw/cpu_r1.csv` 有 51 个有效样本、单核口径中位 137.1%（整机 11.4%）。正确做法始终是：在终端 B 启动 `load.py` 的**同一时刻**，立刻到终端 C 启动 `sample_cpu.ps1`。`preflight.py` 是冷连接口径，不能当容量上限；详见 `report.md` §5。
>
> 本次实测的 `netstat` 连接数没有写进 `run.log`；下次应在压测 10 秒左右补一次 `Get-NetTCPConnection` 计数。

### 4.1 先准备 CPU 采样（推荐）与连接数检查

终端 C 先记住被测服务 PID：

```powershell
cd D:\zzz\test\00\lab_kit\lab6
$serverPid = (Get-NetTCPConnection -LocalPort 5001 -State Listen).OwningProcess
$serverPid
```

如果命令不可用，用 `netstat -ano | findstr ":5001"` 找到 `LISTENING` 的 PID。

> 任务管理器是**整机** CPU%；本机 12 逻辑处理器，1 个核满载约为整机 8.3%。推荐用 `sample_cpu.ps1` 采单核口径，再用任务管理器截图留证。

### 4.2 R1：轻接口，并发 5

终端 B：

```powershell
..\..\venv\Scripts\python.exe runlog.py load.py --concurrency 5 --duration 60 --out raw\light_c5.csv
```

R1 开始后，立刻在终端 C 执行：

```powershell
# 约 5 秒时看一次连接数（同机两端都会显示，数量级即可）
Get-NetTCPConnection -LocalPort 5001 -State Established | Measure-Object | Select-Object -ExpandProperty Count

# 采服务进程 CPU，约 55 秒；标签 r1 对应 raw\cpu_r1.csv
powershell -ExecutionPolicy Bypass -File .\sample_cpu.ps1 -ProcessId $serverPid -Seconds 55 -Label r1
```

（如果不用脚本，就提前打开任务管理器 → 详细信息 → 找到该 PID 的 `python.exe` → 在压测进行中读 CPU 列并截图。整机读数 `× 12` 约等于单核口径。）

### 4.3 R2：轻接口，并发 20

终端 B：

```powershell
..\..\venv\Scripts\python.exe runlog.py load.py --concurrency 20 --duration 60 --out raw\light_c20.csv
```

终端 C 重复采样（标签改成 r2）：

```powershell
powershell -ExecutionPolicy Bypass -File .\sample_cpu.ps1 -ProcessId $serverPid -Seconds 55 -Label r2
```

### 4.4 R3：重查询，并发 20，`kw=item-0001`

终端 B：

```powershell
..\..\venv\Scripts\python.exe runlog.py load.py --concurrency 20 --duration 60 --path "/api/search?kw=item-0001" --out raw\heavy_c20.csv
```

终端 C 采样（标签 r3）：

```powershell
powershell -ExecutionPolicy Bypass -File .\sample_cpu.ps1 -ProcessId $serverPid -Seconds 55 -Label r3
```

### 4.5 R4：重查询，并发 20，`kw=zzzz`（0 命中对照）

终端 B：

```powershell
..\..\venv\Scripts\python.exe runlog.py load.py --concurrency 20 --duration 60 --path "/api/search?kw=zzzz" --out raw\heavy_c20_nohit.csv
```

终端 C 采样（标签 r4）：

```powershell
powershell -ExecutionPolicy Bypass -File .\sample_cpu.ps1 -ProcessId $serverPid -Seconds 55 -Label r4
```

> 每轮之间不要重启服务，不要同时跑别的重任务。四轮的 `load.py` 输出都会由 `runlog.py` 追加进 `run.log`，每段有命令行和时间戳。
> 不要把 `--out` 写成已经存在的同名文件后反复覆盖；每轮文件名不同。

## 5. 从 CSV 复算（错误率/错误类型/分位）

四轮跑完后，终端 B：

```powershell
..\..\venv\Scripts\python.exe runlog.py verify_raw.py raw\light_c5.csv raw\light_c20.csv raw\heavy_c20.csv raw\heavy_c20_nohit.csv
```

把输出里的 `rows/ok/err/err_types/error_rate/mean/median/p90` 填到：

- `results.md` §4；
- `report.md` §3.8 的复算表；
- 错误类型分布填到 `results.md` §5、`report.md` §3.5。

核对：

- 每份 CSV 的 `rows` = `load.py` 打印的“总请求”；
- `ok` / `err` = 打印的“成功 / 错误”；
- 复算错误率 = 打印错误率（四舍五入误差除外）；
- 不一致先查 `--out` 路径是否写错、文件是否被覆盖；不要改 CSV。

## 6. 填表（结果只从 run.log / CSV 抄）

### 6.1 填 `results.md`

- §1：`preflight.py` 的延迟与命中数；
- §2：每轮 `load.py` 打印的“总请求/成功/错误/TPS/平均/中位/P90/错误率”，CPU 用 `raw/cpu_*.csv` 中 `cpu_pct_single_core > 0` 的有效样本中位 + 整机口径（`sample_cpu.ps1` 控制台汇总含压测结束后的 0 值，会略低）；
- §3：R1→R2、R2→R3、R3→R4 三组对照；
- §4：`verify_raw.py` 复算；
- §5：`err_types` 分类；
- §6：假设与证伪。

### 6.2 填 `report.md`

- §3.1：preflight 的单请求延迟；
- §3.2：每一步的结果；
- §3.3：D 表四行；
- §3.4：实测连接数；`TIME_WAIT` 情况（本次没有记录到 `run.log`，报告 §5 已说明；如需补，重跑一个 10s 的 R2 并记录 `Get-NetTCPConnection` 计数）；
- §3.5：错误类型分布表；
- §3.6：H1–H3 的实测判定 + 证伪实验观测；
- §3.7：局限性已写好，可按你的实测补一句“CPU 打满的是单进程单核”；
- §3.8：CSV 行数/复算表；
- §4：结论（把 `【】` 换成你的数字，写“CPU 打满/加并发没用”之类判断）；
- §5：问题与归因；
- §7：自评打勾 + 自评分。

> 关键句式（数据吻合时用）：
> “R1→R2 只把并发从 5 提到 20，TPS 只从 __ 升到 __（+__%），被测服务单核口径 CPU 已到 __%（整机 __%，约 __ 个逻辑核）——CPU 已经打满，瓶颈不在并发度；继续加并发不会带来吞吐。”
>
> 如果数据不是这个形态，就如实写“还在线性区”或“延迟先恶化”，不要为了套 rubric 改数字。

## 7. 假设与证伪（AI 留痕，至少 3 轮）

> **注意**：`report.md` §6 的 3 行已全部清空为占位，不能用本次会话（AI 读任务包/填报告）的记录。请用你**本人**实际用过的 AI（其他模型/其他会话）重新做 3 轮，把真实提示词和 AI 输出填进去。

下面三个提示词是**可选模板**，不是已发生记录：

**第 1 轮（解释指标，建立口径）**

```text
你是性能测试工程师。请用不超过 300 字解释：TPS、平均延迟、中位延迟、P90、错误率、并发数、CPU%（单核/整机）在性能压测中的含义与区别；再指出“只跑一轮/只看平均值/把整机 CPU% 当进程 CPU%”这三个常见误判。不要引用我没有提供的数据，不要编造实验结果。
```

**第 2 轮（提 3 条假设）**

```text
你是性能工程师。请只根据下面两个文件（不要把未实测的数值写成事实）提出 3 条待验证的性能瓶颈假设，每条标注 [事实] 或 [推测]，并给出一个 30 分钟内可完成的验证实验：
- server.py：ThreadingHTTPServer（HTTP/1.1）；/api/products 返回 3 条固定商品；/api/search 对 2000 条 CATALOG 逐条做 SequenceMatcher 模糊匹配。
- load.py：每个 worker 一条 keep-alive 连接；TPS=成功数/wall；P90 用 sorted[int(n*0.9)-1]；timeout=5s。
要求：每条假设必须说明它对应 R1/R2（轻接口 5→20 并发）还是 R3/R4（重查询 item-0001 vs zzzz）中的哪组对照。
```

**第 3 轮（用实测数据判定）**

```text
你是性能工程师。下面是实验 6 的真实数据（R1–R4 表、单请求延迟、CPU 采样、错误类型）。
请：
1) 判断 H1–H3 哪条被证伪，解释原假设为什么错；
2) 指出我的归因里没有数据支撑的句子；
3) 检查我是否满足：①先定义指标 ②连接复用 ③并发提到 20 吞吐不涨=CPU 打满 ④同机局限 ⑤错误率与功能缺陷分开。
数据：……
```

把 AI 输出、你采纳/修改的内容、核对方式填到 `report.md` §6 第 3 轮，并把结论填到 §3.6。AI 如果又把推测写成事实，按 `[推测]` 改回来。

## 8. 收尾检查

- `run.log`：用编辑器打开应为正常 UTF-8 中文，不是乱码/二进制；**不手改**。
- `raw/*.csv`：只读检查行数，**不编辑**。
- `app/server.py`、`load.py` 没改。
- 四轮 CSV 都在：`raw\light_c5.csv`、`raw\light_c20.csv`、`raw\heavy_c20.csv`、`raw\heavy_c20_nohit.csv`。
- `report.md`、`test_plan.md`、`results.md` 的所有 `【待填】` 都已替换（除了你决定留空的说明）。
- 提交附件按作业最后一行以 `report.md` + `run.log` 为主；`test_plan.md`、`results.md`、`raw/*.csv` 留在 `lab_kit\lab6` 作为过程证据，老师若要求再按页面提示补交。

可选：分阶段 Git 提交（只 add 本实验文件，不要 `git add -A`）：

```powershell
cd D:\zzz\test\00
git status --short -- lab_kit/lab6
git add lab_kit/lab6/test_plan.md lab_kit/lab6/report.md lab_kit/lab6/results.md lab_kit/lab6/RUNBOOK.md lab_kit/lab6/runlog.py lab_kit/lab6/preflight.py lab_kit/lab6/verify_raw.py lab_kit/lab6/sample_cpu.ps1
git commit -m "lab6: 压测方案、指标口径与报告骨架"
# 跑完后
git add lab_kit/lab6/raw lab_kit/lab6/run.log lab_kit/lab6/results.md lab_kit/lab6/report.md lab_kit/lab6/test_plan.md
git commit -m "lab6: R1-R4 实测、CSV 复算与证伪"
```

最后按平台要求命名（示例）：`HW-LAB6_3224004386_钟籽妍_report.md`、`HW-LAB6_3224004386_钟籽妍_run.log`。
