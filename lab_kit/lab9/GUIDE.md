# 实验九操作手册｜把 lab1–lab5 的测试接进 CI

> 本手册按“**能触发 → 能阻断 → 能看结果 → 有前后数字 → 有排除项**”五步走。
> 需要你实际动手的部分是：建 GitHub 仓库、push、配置分支保护、做一次失败演练、填 `report.md` 的【待填】。
> **不要改** lab1/lab3/lab4/lab5/lab8 的 `app/`、`site/`；也不要覆盖 `lab_kit/lab9/` 自带的审 AI 文件。

## 0. 先搞清楚这版 lab9 的版本

本工作区 `lab_kit/lab9/` 自带的是另一版“审 AI”任务（`README.md`、`audit_template.md`、`check_audit.py`、`ai_cases/`）。
本次评分点是“自动化接进流水线”，所以你要用的是**下面这些文件**，而不是 `audit_template.md`：

| 类别 | 文件 | 说明 |
|---|---|---|
| 只读输入 | `lab_kit/lab1/tests/test_price_work.py` | 18 条单测；**只跑这个文件**，不要跑整个 `tests/` |
| 只读输入 | `lab_kit/lab3/tests/test_classify.py`、`test_classify_work.py` | 13 条单测（9 + 4） |
| 只读输入 | `lab_kit/lab4/tests/test_order_stub.py`、`test_order_mock.py`、`test_order_stub_work.py`、`test_order_mock_work.py` | 20 条单测（4 + 2 + 8 + 6） |
| 只读输入 | `lab_kit/lab5/tests/test_api.py`、`lab_kit/lab5/app/api.py` | 20 条接口用例；CI 要先启动 Flask |
| 只读输入（夜间） | `lab_kit/lab8/tests/test_ui.py`、`server.py`、`ui_browser.py`、`site/index.html` | 6 条 UI；不进主干 |
| 交付 | `.github/workflows/test.yml` | 主干流水线（**已写好 v2**） |
| 交付 | `.github/workflows/nightly.yml` | 夜间 UI（可选，但建议保留，用于回答评分点⑤） |
| 交付 | `lab_kit/lab9/pyramid.md` | 金字塔分层与 51:20:6 比例（**已填好静态部分**） |
| 交付 | `lab_kit/lab9/report.md` | 报告（**已填静态部分，结果处留空**） |
| 计时参考 | `lab_kit/lab9/workflow_v1_baseline.yml` | 只用于拿 R1 的“单 job、无缓存”基线，不是最终交付 |
| 本手册 | `lab_kit/lab9/GUIDE.md` | 就是你现在读的 |

**不改的东西**：lab1/3/4/5/8 的 `app/`、`site/`；lab9 的审 AI 文件；`lab_kit/lab*` 自带的 `report_template.md` 等。

---

## 1. 本机先确认（不要求跑出 lab9 结果，但建议做）

在仓库根目录 `D:\zzz\test\00` 打开 PowerShell：

```powershell
cd D:\zzz\test\00
.\venv\Scripts\python.exe -V
git --version
git status --short
.\venv\Scripts\python.exe lab_kit\check_env.py --no-ui   # 可选；把汇总行填进 report.md §2.1
```

逐层跑一遍，确认你知道“哪层会红”：

```powershell
# lab1（只跑工作副本）
cd D:\zzz\test\00\lab_kit\lab1
..\..\venv\Scripts\python.exe -m pytest tests\test_price_work.py

# lab3
cd ..\lab3
..\..\venv\Scripts\python.exe -m pytest tests

# lab4
cd ..\lab4
..\..\venv\Scripts\python.exe -m pytest tests
```

lab5 需要两个终端：

```powershell
# 终端 A
cd D:\zzz\test\00\lab_kit\lab5
..\..\venv\Scripts\python.exe app\api.py

# 终端 B
cd D:\zzz\test\00\lab_kit\lab5
..\..\venv\Scripts\python.exe -m pytest tests --deselect "tests/test_api.py::test_create_order_amount_rounds_half_up"
```

预期：lab1 18 passed、lab3 13 passed、lab4 20 passed、lab5 19 passed（TC-20 故意排除）。
如果 lab5 报“服务未启动/5050 不可达”，先确认终端 A 的 Flask 还在跑；不要以为是测试写错了。

> 可选：`cd D:\zzz\test\00\lab_kit\lab8`，起 `server.py` 后用另一个终端跑 `..\..\venv\Scripts\python.exe -m pytest tests`，预期 6 passed。
> 跑完记得关掉两个服务窗口（或 Ctrl+C）。

---

## 2. Git 基线：先决定第一次推什么

当前仓库没有 remote。先确认：

```powershell
cd D:\zzz\test\00
git remote -v
```

现在应该没有输出。下一步要建 GitHub 仓库，但**第一次 push 先推 v1 基线**（单 job、无缓存），
这样才有“优化前”的耗时数字。v2 已经在 `.github/workflows/test.yml` 里，先备份它：

```powershell
Copy-Item .github\workflows\test.yml $env:TEMP\lab9_test_v2.yml -Force
```

用 v1 覆盖当前 workflow：

```powershell
Copy-Item lab_kit\lab9\workflow_v1_baseline.yml .github\workflows\test.yml -Force
```

> `workflow_v1_baseline.yml` 与 v2 的测试命令完全相同（lab1 指定文件、lab5 排除 TC-20、都有 JUnit），
> **主要差别**：v1 是单个 job 串行、没有 pip 缓存；v2 是 `unit`/`api` 两个 job 并行、有 pip 缓存。
> 这样前后差值才是缓存/并行带来的，不是“少跑了测试”。

把 lab9 需要的文件加入 Git（不要 `git add -A` 把不相关的大文件一起推）：

```powershell
git status --short
git add .github lab_kit/lab9 lab_kit/lab8/tests/test_ui.py
git commit -m "lab9: v1 baseline workflow, pyramid, report and guide"
```

> 为什么加 `lab_kit/lab8/tests/test_ui.py`：如果它还没提交，GitHub 上就还是旧的 2 条骨架版；
> 夜间 UI 要跑你改好的 6 条，所以这个文件必须提交（`lab8` 其他未跟踪文件不是运行必需）。
> 如果你不想做夜间任务，可以不提交它；但 `report.md` 的 51:20:6 和 `nightly.yml` 会与仓库不一致。

---

## 3. 建 GitHub 仓库并第一次 push

### 3.1 网页方式（推荐，最不容易踩坑）

1. 登录 GitHub → 右上角 `+` → `New repository`；
2. 仓库名例如 `se-test-lab9`；Public/Private 都可以（Private 也有免费 Actions 额度）；
   **如果选 Private，老师打不开 run 链接**，所以报告里必须附日志摘录/截图，或者把仓库设为 Public；
3. **不要勾** “Add a README file”“Add .gitignore”“Choose a license”（勾了会多出一次提交，push 可能被拒）；
4. 点 `Create repository`，复制仓库 URL。

回到 PowerShell：

```powershell
cd D:\zzz\test\00
git remote add origin https://github.com/<你的用户名>/se-test-lab9.git
git push -u origin main
```

如果 `origin` 已经存在：

```powershell
git remote set-url origin https://github.com/<你的用户名>/se-test-lab9.git
git push -u origin main
```

### 3.2 `gh` 命令行方式（装了 GitHub CLI 才用）

```powershell
gh auth login
gh repo create se-test-lab9 --public --source . --remote origin --push
```

> 第一次 push 可能会弹浏览器登录/Git Credential Manager，按提示授权即可。

### 3.3 看第一次运行（R1）

1. 打开仓库 → `Actions` → 左侧 `lab9-ci` → 最新一次运行；
2. 记录：**run 链接**、**总耗时**（run 页面顶部/摘要）、`test` job 的耗时；
3. 这就是 `report.md` §3.6 的 **R1（v1 单 job、无缓存）**。

---

## 4. 切回 v2，拿 R2 和 R3

把备份的 v2 恢复：

```powershell
cd D:\zzz\test\00
Copy-Item $env:TEMP\lab9_test_v2.yml .github\workflows\test.yml -Force
git add .github/workflows/test.yml
git commit -m "lab9: v2 split unit/api jobs and cache pip"
git push
```

这次触发的是 v2：`unit` 和 `api` 两个 job 并行。

- **R2**：这次运行是首次 v2，缓存应为 **miss**。记录 `unit`/`api` 各自耗时、总耗时、
  日志里的 `Cache not found for input keys: ...`。
- **R3**：等 R2 跑完后，在同一个 run 页面点右上角 `Re-run all jobs`（不要只重跑失败 job），
  再记一次总耗时；这次应看到 `Cache restored from key: ...`。如果仍是 miss，看 §10 排错。

把 R1/R2/R3 填进 `report.md` §3.6。记得写清：**哪轮是冷缓存、哪轮是命中、总耗时从多少到多少**。

---

## 5. 配置分支保护（让失败真正阻断合并）

v2 至少成功跑过一次后（这样 `unit`/`api` 这两个 check 才会出现在搜索框里），去 GitHub 仓库设置：

**入口 A（Branch protection rule）**

1. `Settings` → `Branches` → `Add branch protection rule`；
2. `Branch name pattern` 填 `main`；
3. 勾选 `Require status checks to pass before merging`；
4. 在搜索框里搜 `unit`，选中；再搜 `api`，选中；
5. 建议勾选 `Require branches to be up to date before merging`；
6. `Create` / `Save changes`。

**入口 B（Rulesets）**

1. `Settings` → `Rules` → `Rulesets` → `New branch ruleset`；
2. Target branches 选 `main`；
3. 勾选 `Require status checks to pass`，添加 `unit`、`api`；
4. 保存。

验证：随便开一个 PR，Checks 区应出现 `unit` 和 `api`；红色时 Merge 按钮应被禁用/提示 required status。
【待填：把设置页截图或链接写进 `report.md` §3.3/§3.4】

> 如果仓库是 Private 且你的账号看不到 Branch protection，先试 Rulesets；再不行就说明“未启用分支保护”，
> 但那样只能证明“变红”，不能证明“阻断合并”，评分点②会吃亏。尽量把保护打开。

---

## 6. 失败演练：故意改错一条断言（评分点③）

> 这是**刻意制造的真实失败**，不是 lab5 F17；目的是证明流水线会红、失败能定位到断言、改回后能绿。
> 不要直接改 `main`（分支保护也会挡你），用分支 + PR。

### 6.1 建分支、改断言、push

```powershell
cd D:\zzz\test\00
git checkout main
git pull
git checkout -b ci/demo-fail
```

用编辑器（VS Code / 记事本）打开 `lab_kit/lab1/tests/test_price_work.py`，找到第 55 行附近：

```python
# 改前（正确）
assert calc_tax(100, "general") == pytest.approx(13.00)

# 改后（故意错）
assert calc_tax(100, "general") == pytest.approx(13.01)
```

确认 diff：

```powershell
git diff -- lab_kit/lab1/tests/test_price_work.py
```

提交并 push：

```powershell
git add lab_kit/lab1/tests/test_price_work.py
git commit -m "ci: 故意改错断言，验证流水线阻断"
git push -u origin ci/demo-fail
```

> 也可以装 `gh` 后：`gh pr create --base main --head ci/demo-fail --title "ci: 验证失败阻断" --body "故意改错 lab1 断言"`；
> 或者直接在 GitHub 页面从 `ci/demo-fail` 开 PR 到 `main`。

### 6.2 记录失败

1. 打开 PR → Checks，`unit` 应为红，`api` 应为绿；
2. 点 `unit` → `lab1 单元测试` 步骤 → 复制失败段（含 `FAILED ...::TestCalcTax::test_general` 和 assert 对比）；
3. 确认 Merge 按钮被阻断；
4. 复制 run 链接、PR 链接，填 `report.md` §3.5；
5. 这张红色截图/日志就是评分点③的证据。

### 6.3 改回、转绿

把第 55 行改回 `13.00`：

```powershell
git diff -- lab_kit/lab1/tests/test_price_work.py
git add lab_kit/lab1/tests/test_price_work.py
git commit -m "ci: 恢复断言，验证转绿"
git push
```

等新的 run 跑完：`unit`/`api` 都绿，PR 的 Merge 按钮恢复。记录修复 commit、绿色 run 链接。
然后可以合并这个 PR（或关闭）；合并后 `main` 上留下“故意失败 → 恢复”的完整历史，便于老师核对。

---

## 7. 夜间 UI（评分点⑤，可选但建议）

`nightly.yml` 已写好：每周一 02:30（北京时间）自动跑，也可手动：

1. 确认 `.github/workflows/nightly.yml` 已 push；
2. `Actions` → 左侧 `lab9-nightly-ui` → `Run workflow` → 分支 `main` → `Run workflow`；
3. 它会装 Playwright/Chromium、起 `lab8` 站点、跑 6 条 UI；
4. 记录 run 链接（不需要每天都成功；它证明“UI 不进主干、走夜间”的机制存在）。

> 别把 UI 加回 `test.yml`。`report.md` §3.7 和 `pyramid.md` §5 已经写明理由与时机。

---

## 8. 填 `report.md` 的【待填】清单

按顺序填，别漏：

1. 头部：姓名/学号、班级、实验用时、提交日期、GitHub 仓库 URL；
2. §2.1：本地 `python -V`、`pip list` 输出、`check_env.py` 汇总；
3. §3.3：分支保护设置截图/链接（以及你选的是 Branch protection 还是 Ruleset）；
4. §3.4：push 触发、PR 触发、失败阻断、修复转绿四条 run 链接；
5. §3.5：失败日志摘录（原样，至少包含 `FAILED ...` 和 assert 对比）、失败/修复 commit、run 链接；
6. §3.6：R1/R2/R3 总耗时、unit/api job 耗时、缓存 miss/hit 日志；
7. §4：补一句带数字的判断；
8. §5：补你实际遇到的卡点；
9. §6：第 2、3 轮 AI 对话；
10. §7：每条评分点的“做到了吗”和自评分；
11. §8：run 链接、日志附件、commit 列表。

**不要编数字**：耗时、日志、run 链接必须来自你自己的 Actions 页面。
如果某一步没做（例如没做 v1），就把该行写成“未做/未启用”，不要填一个假数字。

---

## 9. 提交清单

本次评分点要求交：

- `.github/workflows/test.yml`（主干）
- `lab_kit/lab9/pyramid.md`
- run 链接 / 日志摘录（放在 `report.md` §3.4–§3.6，或另存附件）
- `lab_kit/lab9/report.md`（改名 `HW-LAB9_学号_姓名_report.md`）

建议再附：`lab_kit/lab9/GUIDE.md`、`nightly.yml`、失败/成功 run 的日志下载包。
平台每次最多 5 个附件、单个 ≤8MB；`report.md` 里已有大部分内容，附件不要重复堆。

**下载 Actions 日志**（要“原始日志”时用）：

1. 打开某次 run；
2. 右上角 `...` → `Download log archive`；
3. 解压后把 `unit`、`api` 的 `.txt` 原样保存，不要手改；
4. 在 `report.md` 里粘贴摘录，并保留 run 链接。

> 如果平台按“每节 report.md + run.log”的通用口径要 `run.log`：
> 把**失败 run**和**修复后 green run**的日志分别原样保存为 `lab_kit/lab9/run_failed.log`、`run_green.log`；
> 若只能交一个 `run.log`，就按时间顺序把两次日志拼接，并在文件开头用一行注明“失败 run / green run 来源链接”，
> **不要删改日志正文**。报告里的摘录不能代替原始日志文件。

**建议的 Git 提交节奏**（满足课程“每节 ≥3 次提交”的印象）：

1. `lab9: v1 baseline workflow, pyramid, report and guide`
2. `lab9: v2 split unit/api jobs and cache pip`
3. `ci: 故意改错断言，验证流水线阻断`（分支）
4. `ci: 恢复断言，验证转绿`（分支）
5. `lab9: 填写 CI 实测结果与报告`（填完 §8 后）

---

## 10. 排错

| 现象 | 原因 | 处理 |
|---|---|---|
| Actions 完全没有运行 | workflow 不在默认分支 / GitHub Actions 被禁用 / YAML 解析失败 | 确认 `.github/workflows/test.yml` 在 `main`；仓库 `Settings → Actions` 允许；看 Actions 页顶部报错行 |
| YAML 报 `Invalid workflow file` | 缩进/冒号/中文空格 | 用 VS Code 的 YAML 校验，重点看 `on:`、`jobs:`、`steps:` 的缩进 |
| `ModuleNotFoundError: No module named 'app'` | 没在 lab 目录下跑 | 每个测试 step 都要 `working-directory: lab_kit/labN`（已写） |
| lab1 报 `ModuleNotFoundError: price` | 跑成了 `tests/`，收到了 `test_ai.py` | 只跑 `tests/test_price_work.py`（已写） |
| lab5 报“服务未启动或 5050 不可达” | Flask 没起来/起得太慢 | 看 `api` job 的 `失败时输出 lab5 服务日志`；确认 5050 没被占用；等待循环是否 30 秒 |
| lab5 的 TC-20 失败 | 真缺陷 F17，不是配置问题 | 主干已 `--deselect`；要验证缺陷就单独跑它，修 F17 后删 deselect |
| `X passed` 汇总行不见了 | `pytest.ini` 的 `-q` 再加命令行 `-q` = `-qq` | CI 命令不要加 `-q`；看 JUnit/退出码 |
| 缓存一直 miss | 第一次运行、key 包含的 requirements 变了、runner OS/Python 变了 | 看日志 `Cache not found for input keys`；同依赖再跑一次；不要手改 key 的 hash 部分 |
| 分支保护里搜不到 `unit`/`api` | v2 还没成功跑过，check 还没注册 | 先让 v2 在 `main` 或 PR 上跑一次，再回设置页搜索 |
| 失败后 Merge 仍可点 | 没开分支保护，或没选中这两个 check | 回到 §5；必须是 “Require status checks to pass” |
| 夜间 UI 缺浏览器 | runner 没有 Chrome/Chromium | `nightly.yml` 已执行 `python -m playwright install --with-deps chromium`；看日志 |
| 本地 `act` 报 Docker 未启动 | act 依赖 Docker | 先启动 Docker Desktop；或直接用 GitHub（推荐） |

### 10.1 如果不用 GitHub，只想本机验证

先按 §1 的本地命令逐层跑，Flask 起好后跑 lab5。要“跑 workflow 本身”可装 `act`（需要 Docker Desktop）：

```powershell
winget install nektos.act
act push -W .github/workflows/test.yml
```

> `act` 对 `actions/cache@v4` / `actions/upload-artifact@v4` 的本地支持取决于版本，可能只跑测试不保存 artifact；
> 评分点②要求能触发、能阻断，**最稳的还是 GitHub + 分支保护**。act 只作为没有账号时的补充演示。

---

## 11. 一句话记住这五个评分点

1. **金字塔**：51:20:6，单测 > 接口 > UI；接口偏厚、UI 偏薄都有理由（`pyramid.md`）。
2. **触发与阻断**：`on: push/pull_request` + 分支保护 required checks，失败不能合并。
3. **真实失败**：故意改错 `TestCalcTax::test_general`，日志里有断言对比，改回后转绿。
4. **耗时**：v1 单 job 无缓存 → v2 双 job + pip 缓存，R1/R2/R3 三个数字，key = OS + Python + requirements hash。
5. **排除项**：lab8 UI 走夜间；lab5 TC-20 隔离；lab7 故意红；lab6 压测；lab2 不跑；lab1 的重复/坏导入测试不跑。

branch protection test
