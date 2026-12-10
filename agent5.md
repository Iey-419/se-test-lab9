# agent5.md — 本工作区（软件测试实验包）作业手册

> 本文件是给"在这个目录里干活的人 / AI 代理"看的操作手册，只讲三件事：
> **这项目是干什么的**、**怎么跑怎么测**、**哪些文件不许动、要写的东西放哪**。
> 本文件本身是新建的，不属于任务包自带文件。
>
> 生成依据：`实验指导手册_V4.2.md`、`领取与提交说明.md`、`实验报告模板.md`、`lab_kit/README.md`
> 以及 `lab_kit/lab1 … lab8` 各自的 README / 源码。版本口径 V4.2（2026-11-14 修订）。

---

## 一、这个项目是干什么的

广东工业大学《软件测试》课程的**本地实验任务包**（V4.2）。学生**在自己的电脑上**完成
**7 节必做（实验 1–7）+ 2 节选修（实验 8、9）**，每节 3 课时。

* 被测对象是**随包下发的本地小程序**，全部跑在 `127.0.0.1`，
  **不需要** Docker / MeterSphere / JMeter / Halo / Jenkins / 数据库，也不许压外网或共享服务。
* 课程两条轨道互相验证：笔试（不能用 AI）考"离开 AI 也懂"，实验（可用 AI 但必须留痕）考"会用 AI 把事做成、且看得出 AI 哪里错"。
* 每节都要交两样：`report.md`（按模板填）+ `run.log`（`pytest` 等命令的**原始输出**，不许手抄、不许截图代替）。
* 每节还必须留 AI 留痕（四栏：我的提示词 / AI 原始输出 / 我改了什么·为什么 / 核对方式，**≥3 轮**），
  以及诚信四件套（录屏、≥3 次 Git 提交、随机线上口试、限时手写）。

### 目录结构

```
D:\zzz\test\00\
├─ 实验指导手册_V4.2.md      ← 总纲：每节怎么做、交什么、评分档位
├─ 领取与提交说明.md          ← 学生速查页：准备、流程、交到哪、三条硬规矩
├─ 实验报告模板.md            ← 报告骨架（每个 lab 里还有一份 report_template.md）
├─ agent5.md                 ← 本文件（新建）
├─ .vscode\settings.json
├─ venv\                     ← 已建好的虚拟环境（pytest / coverage / pytest-cov / flask / requests 已装）
└─ lab_kit\
   ├─ README.md              ← 一次性准备总览 + 每个实验怎么跑
   ├─ check_env.py           ← 环境自检脚本（在包根目录执行）
   ├─ lab1\                  ← 单元测试与断言（app/price.py + SPEC.md + 13 个空壳测试）
   ├─ lab2\                  ← 黑盒方法族选型（纯纸面：需求 A/B + 三张表模板，无 app/tests）
   ├─ lab3\                  ← 白盒覆盖与基路径（app/classify.py + 速成材料）
   ├─ lab4\                  ← Stub/Mock 与集成策略（app/order、app/integration_demo）
   ├─ lab5\                  ← 接口测试（Flask app/api.py + openapi.json，端口 5050）
   ├─ lab6\                  ← 性能压测（标准库 server.py + load.py，端口 5001）
   ├─ lab7\                  ← 缺陷—回归—报告闭环（app/bank.py + 缺陷单模板）
   └─ lab8\                  ← 选修：UI 自动化与"臆想率"（server.py + site/index.html，端口 8010）
```

**没有 lab9 目录**：实验 9（质量治理与审计证据链，选修 +3）不提供新代码，复用 1–8 节产物写失败案例集。

### 各实验的产物与关键点（照这个对照进度）

| 实验 | 必做/选修 | 核心产物 | 关键点 |
|---|---|---|---|
| 0 | 门槛 | `check_env.py` 完整输出 | 必须 **FAIL 0**；只允许 flask（实验 5 前）、Playwright（实验 8 前）两项 SKIP |
| 1 | 必做 | 13 个空壳补成有效断言、覆盖率、变异测试对照 | 目标 ≥70% 覆盖率；3 个变异（边界/阈值/顺序），**至少 1 个存活**并写清要补哪条断言 |
| 2 | 必做 | 等价类表 + 边界值表 + 判定表 | 不写代码；判定表 ≥8 条规则；边界值含 ±0.01；不许把"不可能规则"删掉不留痕 |
| 3 | 必做 | 控制流图、N/E/V(G)、三档覆盖、基路径、纸面 vs 实测对账 | N/E/V(G) 两种算法必须一致；基路径条数 = V(G)；差异逐条解释 |
| 4 | 必做 | Stub ≥6 条、Mock 交互断言、过度 Mock 清单、三策略对比 | `overmock.md` ≥2 条；三策略的"缺陷最早发现层级"必须实跑得来 |
| 5 | 必做 | 事实表 ≥12 行、用例 ≥12 条、抓到的那处缺陷、失败三分类 | 断言只判 200 = 1 档；有 1 个"按规格实现不了"的缺陷 |
| 6 | 必做 | `plan.md`、R1–R4 四轮压测表、假设标注、证伪实验 | 原始 CSV 不可编辑；至少 1 条假设被证伪；只压 127.0.0.1:5001 |
| 7 | 必做 | 3 张缺陷单、BUG-01 修复 + 回归、Go/Conditional Go/No-Go | 起点就是 **4 失败 / 1 通过**，不是环境坏了；只修 BUG-01，在 `fix/` 分支 |
| 8 | 选修 +5 | 事实表 ≥10 行、臆想率、稳定性治理前后对比 | 臆想率 0%、不许 `time.sleep` 硬等、不许改 `site/` |

**当前进度（按目录实际内容判断）**：lab1 已完成（已有 `report.md`、`run.log`、填好的 `tests/test_price.py`、`tests/test_ai.py`）；
lab2–lab8 只有自带骨架，尚未开始。

---

## 二、常用命令（怎么做、怎么跑、怎么测）

> **统一约定**
> * 所有命令都在**包根目录** `D:\zzz\test\00`（或对应 lab 目录）执行；路径不要含中文和空格。
> * 本机已有根目录虚拟环境 `venv\`。在包根目录用 `.\venv\Scripts\python.exe`；
>   若已 `.\venv\Scripts\activate`，直接用 `python` 即可。
> * 一律用 `python -m pytest` / `python -m coverage`，不要指望 `pytest` 在 PATH 里。
> * 测试文件导入的是 `app`，`pytest.ini` 里已写 `pythonpath = .`，所以**必须先 `cd` 进 lab 目录**再跑。

### 2.1 环境准备与自检（一次性）

```powershell
# 在包根目录
.\venv\Scripts\python.exe -V
.\venv\Scripts\python.exe -m pip install -U pip
.\venv\Scripts\python.exe -m pip install -r lab_kit\lab1\requirements.txt   # 实验 1、3
.\venv\Scripts\python.exe -m pip install -r lab_kit\lab4\requirements.txt   # 实验 4
.\venv\Scripts\python.exe -m pip install -r lab_kit\lab5\requirements.txt   # 实验 5
.\venv\Scripts\python.exe -m pip install -r lab_kit\lab7\requirements.txt   # 实验 7
.\venv\Scripts\python.exe -m pip install -r lab_kit\lab8\requirements.txt   # 实验 8（装 playwright）

# 自检（包根目录执行，脚本不依赖当前目录）
.\venv\Scripts\python.exe lab_kit\check_env.py --no-ui   # 实验 1–7
.\venv\Scripts\python.exe lab_kit\check_env.py           # 实验 8（会查 Chrome/Edge/内置 Chromium）
```

合格标准：**没有 FAIL**；SKIP 只允许 `flask`（实验 5 之前）和 `Playwright`（实验 8 之前）。
有 FAIL 就照输出里的"修复:"命令做，再跑一遍。

### 2.2 每个实验怎么跑

```powershell
# 实验 1 —— 单元测试 + 覆盖率
cd lab_kit\lab1
..\..\venv\Scripts\python.exe -m pytest -q tests\
..\..\venv\Scripts\python.exe -m pytest -q tests\ --cov=app --cov-report=term-missing
# 或一键：run.bat（Windows）

# 实验 2 —— 不跑代码，只填表
cd lab_kit\lab2
# 产物：等价类表 / 边界值表 / 判定表 / misuse.md / selection.md

# 实验 3 —— 白盒 + 分支覆盖
cd lab_kit\lab3
..\..\venv\Scripts\python.exe -m coverage run --branch --source=app -m pytest -q
..\..\venv\Scripts\python.exe -m coverage report -m
# --source=app 不能省，否则 TOTAL 会把 tests/ 算进去

# 实验 4 —— Stub / Mock / 三策略
cd lab_kit\lab4
..\..\venv\Scripts\python.exe -m pytest -q

# 实验 5 —— 接口测试（开两个终端）
cd lab_kit\lab5
..\..\venv\Scripts\python.exe app\api.py                         # 终端 A：127.0.0.1:5050
..\..\venv\Scripts\python.exe -m pytest -q tests\                 # 终端 B
# 每条用例前已由 autouse fixture 调 POST /api/_reset 复位，别绕过它

# 实验 6 —— 性能压测（开两个终端）
cd lab_kit\lab6
..\..\venv\Scripts\python.exe app\server.py                      # 终端 A：127.0.0.1:5001
..\..\venv\Scripts\python.exe load.py --concurrency 5  --duration 60 --out raw\c5.csv
..\..\venv\Scripts\python.exe load.py --concurrency 20 --duration 60 --out raw\c20.csv
..\..\venv\Scripts\python.exe load.py --concurrency 20 --duration 60 --path "/api/search?kw=item-0001" --out raw\c20_search.csv
# 采 CPU：Windows 用任务管理器截图

# 实验 7 —— 缺陷与回归（起点 4 失败 / 1 通过，正常）
cd lab_kit\lab7
..\..\venv\Scripts\python.exe -m pytest -q
git checkout -b fix/BUG-01     # 只修 BUG-01，只改 app\bank.py
..\..\venv\Scripts\python.exe -m pytest -q

# 实验 8 —— UI 自动化（开两个终端）
cd lab_kit\lab8
..\..\venv\Scripts\python.exe server.py                          # 终端 A：127.0.0.1:8010
..\..\venv\Scripts\python.exe -m pytest -q tests\
..\..\venv\Scripts\python.exe check_selectors.py tests\test_ui.py   # 算臆想率
..\..\venv\Scripts\python.exe flaky_demo.py                          # 稳定性对照（竞态演示）
# 浏览器回落顺序：本机 Chrome → 本机 Edge → 内置 Chromium；
# 只有都没有时才 ..\..\venv\Scripts\python.exe -m playwright install chromium（约 150MB）
```

端口固定：**5050（实验 5）/ 5001（实验 6）/ 8010（实验 8）**。占用了就关掉占用进程，
不要随手改成 5000/8000；真要换必须同时改 `app/*.py` 的 port 和 `tests/` 里的 `BASE`（lab6 是 `load.py` 的 `HOST/PORT`）。

### 2.3 怎么留证据、怎么交

```powershell
# 录原始输出（不要手抄、不要截图代替）—— 用第三节"坑 1"里的 python 写文件法，避免终端编码问题；
# 直接用 PowerShell 的 > 重定向会写成 UTF-16，得到读不出来的 run.log

# Git 轨迹（每节 ≥3 次，分阶段提交）
git init -b main
git add -A
git commit -m "lab5: 建事实表 facts.md"
```

交到平台「实验作业」页：每次作业最多 **5 个附件、单个 ≤8MB**，命名
`HW-LABn_学号_姓名_report.md` / `HW-LABn_学号_姓名_run.log`。
手册里提到的 `facts.md`、`complexity.md`、`cases_whitebox.md`、缺陷单等
**不作为单独文件交**，要作为 `report.md` 的章节写进去。

评分：实验 1–7 占 70%（每次等权），结课一体化手册占 30%，实验 8/9 加分 +5/+3（合计 ≤8，总评封顶 100）。
档位换算 0/1/2/3 档 = 0/50/75/95 分。

### 2.4 三条硬规矩（违反按 0 分）

1. **只测本机 127.0.0.1**：压测不许打外网或共享服务。
2. **`app/` 下的被测程序不许改**。例外只有两个：lab7 在 `fix/` 分支修缺陷并留 diff / 提交记录；
   lab1 任务 5 变异测试可**临时**改一处，跑完必须复原并证明干净（`git status` 无改动、文件哈希与改前一致）。
3. **数字必须自己跑出来**，贴原始输出；手册和模板里的数字只是格式示例，照抄按 0 档。

---

## 三、本工作区的额外约定（重要，优先于手册示例）

### 3.1 任务包自带的文件一律不许动，需要写的都在对应目录里创建副本

`lab_kit/` 下所有自带文件（`app/`、`tests/` 骨架、`SPEC.md`、`openapi.json`、`site/index.html`、
`templates/`、`report_template.md`、`README.md`、`pytest.ini`、`requirements.txt`、`run.sh` / `run.bat`、
`server.py`、`load.py` 等）都视为**只读基线**。要产出内容时，在**同一目录**下新建副本或新文件，
不要覆盖原文件。这样任何一步都能回到出厂状态对照，提交时也不会把"老师给的东西"算成自己的改动。

| 想改的东西 | 不要动 | 改成新建（副本） |
|---|---|---|
| 报告 | `report_template.md` | `report.md`（复制模板后填） |
| lab1 测试骨架 | `tests/test_price.py` | `tests/test_price_work.py`（照骨架重写） |
| lab1 AI 版测试 | `tests/test_ai.py` | `tests/test_ai_audited.py` |
| lab5 接口骨架 | `tests/test_api.py` | `tests/test_api_work.py` |
| lab8 UI 骨架 | `tests/test_ui.py` | `tests/test_ui_work.py` |
| lab2 三张表 | `templates/*.md` | `equivalence.md` / `boundary.md` / `decision_table.md` |
| lab7 缺陷单 | `defects/BUG-01.template.md` | `defects/BUG-01.md`、`BUG-02.md`、`BUG-03.md` |
| 被测程序 | `app/**` | （不改；确实要验证变异的，改前备份、跑完立刻复原） |
| lab8 页面 | `site/index.html` | （不改；要注入竞态用 `?slow=1`） |

注意两点：

* **骨架里的空壳测试仍然会被 pytest 收集**。`lab1/tests/test_price.py` 里没填完的 `pass` 跑起来是绿的，
  会把统计数字污染成"13 passed"。所以跑自己的副本时要**精确指定文件**：
  `python -m pytest -q tests/test_price_work.py`，或先把骨架文件临时改名（不要删）。
* **副本文件名不要和自带文件同名**，否则等于覆盖。

> 例外说明：`lab1` 目录里现有的 `tests/test_price.py` 已在早期被就地填写过（属历史遗留）。
> 从这里开始按本约定执行；lab1 若需重做，请把填写内容搬到 `tests/test_price_work.py`。

### 3.2 本机的坑

1. **中文文件必须用编辑器改，不能用命令行写。**
   Windows PowerShell 5.x 的 `>` / `Out-File` / `echo xxx > file` 默认写 UTF-16LE 或带 BOM，
   `cmd` 用重定向还可能是 GBK；中文一过命令行就乱码，甚至把 `run.log` 变成"二进制文件"读不出来
   （本目录 `lab_kit\lab1\run.log` 现在就是这种情况：它是文本内容，但读出来是二进制）。
   所以：**所有 `.md` / `.py` / `.log` 都用编辑器工具（write / edit）直接写 UTF-8**；
   跑命令的原始输出也尽量用脚本写文件，而不是 shell 重定向：
   ```powershell
   # 推荐：让 Python 自己写 UTF-8 日志
   .\venv\Scripts\python.exe -c "import subprocess,sys; p=subprocess.run([sys.executable,'-m','pytest','-q'],capture_output=True,text=True,encoding='utf-8'); open('run.log','w',encoding='utf-8').write(p.stdout+p.stderr)"
   ```
   若必须用重定向，先 `chcp 65001`，并在 PowerShell 里显式设 `$OutputEncoding` / `$PSDefaultParameterValues['Out-File:Encoding']='utf8'`；
   或者干脆用 `pwsh`（PowerShell 7，默认 UTF-8）。
2. **统一用 `/` 或 `\` 都行，但 `cd` 一定要进 lab 目录**：`pytest.ini` 里的 `pythonpath = .` 是相对 lab 目录的，
   在包根目录直接跑 `pytest lab_kit\lab1\tests` 容易 `ModuleNotFoundError: app`。
3. **别把 `pytest` 当命令**：本机是 `python -m pytest`，且必须用**同一个解释器**装依赖（混用 py / python / venv 会出现"装过却 ModuleNotFoundError"）。
4. **端口**：5050 / 5001 / 8010 被占用时先关占用进程（上一轮服务没关是常见原因），别改端口；
   macOS 上 5000 常被 AirPlay 占用，所以实验 5 用 5050。
5. **lab5 的数据复位**：接口把库存/订单放在模块级全局，下单就扣库存。连续跑十几条后全是 409 是**测试污染**，
   不是缺陷；每条用例前必须调 `POST /api/_reset`（骨架里的 autouse fixture 已做，自己新加的文件不要绕过）。
6. **lab7 起点是红的**：`4 failed / 1 passed` 是设计好的，不是环境坏了。
7. **实验 8 浏览器**：先看本机有没有 Chrome/Edge，有就**不用**下载 Chromium；
   报 `Executable doesn't exist` 是 playwright 版本和已下载浏览器对不上，执行 `python -m playwright install chromium`，**不要去改代码**。
8. **路径**：项目放在纯英文、无空格目录（本目录 `D:\zzz\test\00` 符合）。
9. **当前会话（DSH）的命令行工具在本机会失败**：执行 `pwsh` 时报
   `windows-acl workspace grant failed ... grantWrite(D:\zzz\test\00)`，
   即 DSH 无法给工作区设置 Windows 文件权限，**所有 shell 命令都跑不起来**（读/写/搜索类工具不受影响）。
   需要跑命令验证时，先把本会话切到「完全权限」，或按 `diagnose-windows-sandbox-acl` 修复该目录权限；
   在此之前，本文件里的命令属于**依据文档整理、未逐条实跑验证**。

---

## 四、给下一个接手的人（最短路径）

1. 读 `领取与提交说明.md` → 跑 `check_env.py`，确认 FAIL 0。
2. 从 `lab_kit/README.md` 的"每个实验怎么跑"表里挑当前实验，`cd` 进对应 lab。
3. 先录**基线**原始输出，再做任务；每一步的 `pytest` / `coverage` 输出追加进 `run.log`。
4. 所有新建文件按 3.1 的表格放副本；中文内容用编辑器写 UTF-8。
5. 按 `report_template.md` 填 `report.md`（AI 留痕四栏 ≥3 轮，不许留空）。
6. 交之前在 `app/` 上确认 `git status` 干净，数字全部来自自己的 `run.log`。
