# 实验九：把 lab1–lab5 的测试接进 CI 实验报告

> 本报告按**“自动化接进流水线”**的五个评分点组织：① 测试金字塔与比例、② 触发与阻断、③ 真实失败与转绿、
> ④ 缓存/并行的前后耗时、⑤ 不进主干的测试与运行时机。
> 【待填：…】是必须由本人跑完后补的实测内容；不要用示例数字代替，也不要把日志截图当原始日志。
> 提交前把本文件复制/改名为 `HW-LAB9_学号_姓名_report.md`。

| 项 | 内容 |
|---|---|
| 姓名 / 学号 | 钟籽妍 / 3224004386 |
| 班级 | 软件工程卓越工程师班 |
| 实验环境 | 本地：Windows + 仓库根 `venv\Scripts\python.exe`（Python 3.12.7，pytest 9.0.3，Flask 3.1.3，requests 2.34.2）；CI：`ubuntu-latest` + Python 3.12 |
| 实验用时 | 【待填】 |
| 提交日期 | 【待填】 |
| 仓库 / 流水线 | 【待填：GitHub 仓库 URL，例如 `https://github.com/<user>/<repo>`】 |
| AI 使用 | 用了：方案设计、YAML/报告草稿、排错建议；所有 CI 运行结果由本人触发并核对（见 §6） |

---

## 1. 任务与我的理解

这次要做的不是“再跑一遍测试”，而是把 lab1–lab5 已经做过的测试变成**流水线上的门禁**：

- **能触发**：每次 `push` 和每个 `pull_request` 都自动跑，不靠人工记得执行；
- **能阻断**：测试失败时 job 退出码非零，配合分支保护让 PR 不能合并；不能用 `|| true`、`continue-on-error` 把失败吞掉；
- **能看结果**：从 Actions 页面能看到哪个 job、哪一层、哪条断言失败，并留下 JUnit XML / 日志。

分层上的理解是：lab1、lab3、lab4 是**单元层**（进程内、毫秒级、替身隔离依赖），
lab5 是**接口层**（真实 Flask + HTTP + JSON 契约），lab8 是 **UI 层**（真实浏览器，最慢最不稳）。
lab2 没有可执行测试，lab6 是压测，lab7 的基线本来就是红的——它们都不能按“普通回归集”塞进主干。

**这次的关键判断**：CI 里的“绿”必须来自真实执行。所以我把已知缺陷用例 `lab5::TC-20` 明确隔离，
把 lab1 的重复/坏导入测试排除在收集范围外，而不是让它们把整个流水线染红；同时保留一次**故意改错断言**的
真实失败构建，证明“失败会被阻断、改回后会转绿”。

**规格/环境里发现的模糊点**：

1. `lab_kit/lab9` 自带的 `README.md`、`audit_template.md`、`check_audit.py` 是另一版“审 AI”任务，
   里面没有本实验需要的 `report.md` / `pyramid.md` / workflow 模板；我按本次评分点另建文件，**没有覆盖**任务包自带文件。
2. lab5 的 TC-20 是规格与实现不一致的真缺陷（F17），但 lab9 不允许改 `app/`；所以只能**隔离并登记**，不能靠改 app 转绿。
3. lab1 的 `tests/` 里同时有 `test_price.py`、`test_ai.py`、`test_price_work.py`；直接 `pytest tests/` 会把重复用例和
   `test_ai.py` 的坏导入一起收进来，必须显式指定文件。

## 2. 环境与准备

### 2.1 本地命令与版本

```text
$ .\venv\Scripts\python.exe -V
Python 3.12.7
$ .\venv\Scripts\python.exe -m pip list | Select-String "pytest|coverage|Flask|requests"
【待填：粘贴本地实际输出；至少保留 pytest / Flask / requests 三行】
```

- 起步时遇到的第一个问题及解决：【待填：例如 `pytest` 不在 PATH，改用 `python -m pytest`；或端口占用】
- `check_env.py` 自检（准备阶段）：【待填：粘贴汇总行；lab9 不新增依赖，复用 lab1/lab3/lab4/lab5/lab8 的环境】

### 2.2 文件地图（哪些文件要动、哪些只读）

**只读输入（CI 会用到）**

| 位置 | 文件 | 用途 |
|---|---|---|
| lab1 | `lab_kit/lab1/tests/test_price_work.py`、`app/price.py`、`pytest.ini`、`requirements.txt` | 18 条单测；只读被测程序 |
| lab3 | `lab_kit/lab3/tests/test_classify.py`、`tests/test_classify_work.py`、`app/classify.py`、`pytest.ini`、`requirements.txt` | 13 条单测 |
| lab4 | `lab_kit/lab4/tests/test_order_stub.py`、`test_order_mock.py`、`test_order_stub_work.py`、`test_order_mock_work.py`、`app/order/*`、`pytest.ini`、`requirements.txt` | 20 条单测 |
| lab5 | `lab_kit/lab5/tests/test_api.py`、`app/api.py`、`openapi.json`、`facts.md`、`pytest.ini`、`requirements.txt` | 20 条接口用例；CI 需先启动 `app/api.py` |
| lab8（夜间） | `lab_kit/lab8/tests/test_ui.py`、`server.py`、`ui_browser.py`、`site/index.html`、`requirements.txt` | 6 条 UI 用例，不进主干 |
| 根目录 | `.gitignore` | 已忽略 `venv/`、`__pycache__/`、`.pytest_cache/`，避免把环境推上 GitHub |

**本次新建的文件**

| 文件 | 作用 |
|---|---|
| `.github/workflows/test.yml` | 主干流水线：`push` / `pull_request` 触发，`unit` + `api` 两个 job，失败即 job 失败 |
| `.github/workflows/nightly.yml` | 夜间 UI 流水线：定时 + 手动，只跑 lab8 的 6 条 |
| `lab_kit/lab9/pyramid.md` | 测试金字塔分层、实际用例数、51:20:6 的比例与合理性解释 |
| `lab_kit/lab9/report.md` | 本报告 |
| `lab_kit/lab9/GUIDE.md` | 逐步操作手册（命令、代码、排错、提交检查） |
| `lab_kit/lab9/workflow_v1_baseline.yml` | 计时基线（单 job、无缓存），只用于 R1，不是最终主干 |
| `.github/workflows` 运行产物 | CI 自动生成 `reports/lab1.xml`、`lab3.xml`、`lab4.xml`、`lab5.xml`，作为 artifact 上传 |

**明确不放进主干的文件/测试**

- `lab_kit/lab7/tests/test_bank.py`：缺陷实验的回归集，修完 BUG-01 后仍 3 失败，不能当普通门禁；
- `lab_kit/lab6/load.py`：压测，不是功能测试；
- `lab_kit/lab2/`：只有表，没有可执行测试；
- `lab_kit/lab8/tests/test_ui.py`：UI，走夜间；
- `lab_kit/lab1/tests/test_ai.py`：当前 `from price import` 会 `ModuleNotFoundError`，且内容与工作副本重复；
- `lab_kit/lab1/tests/test_price.py`：与 `test_price_work.py` 重复的 13 条，避免重复计数。

**没有改的东西（硬规矩）**

- lab1/lab3/lab4/lab5/lab8 的 `app/` 与 `site/` 全部未改；
- lab9 自带的 `README.md`、`audit_template.md`、`check_audit.py`、`ai_cases/` 全部未改；
- 没有用 `|| true`、`continue-on-error` 吞掉测试失败；workflow 里 `if: failure()` 的日志步骤只负责显示服务日志，不影响测试步骤的退出码。

### 2.3 任务包版本说明

本工作区的 `lab_kit/lab9/` 里原有的是“审 AI：发现问题，人来评一评”的任务包（`README.md` / `audit_template.md` / `check_audit.py` / `ai_cases/`）。
本次作业的评分点是“自动化接进流水线”（测试金字塔、触发与阻断、失败构建、缓存/并行、排除项），
所以本报告和新建文件按后者组织；原有审 AI 文件**保持原样**，没有拿来充数。若老师要求交审 AI 版，请以该版 README 为准。

## 3. 过程与数据

### 3.1 准备阶段：先确认每层能独立跑

在接 CI 之前，先在本地确认“哪些文件是最终版、哪些会红”：

| 层 | 命令（在对应 lab 目录） | 已登记的结果（来自各 lab `run.log`） | 本次 CI 是否纳入 |
|---|---|---|---:|
| lab1 | `python -m pytest tests/test_price_work.py` | 18 passed | 是 |
| lab3 | `python -m pytest tests/` | 13 passed | 是 |
| lab4 | `python -m pytest tests/` | 20 passed | 是 |
| lab5 | 先起 `app/api.py`，再 `python -m pytest tests/` | 19 passed / 1 failed（TC-20，已知 F17） | 是（排除 TC-20 后 19 条） |
| lab8 | 先起 `server.py`，再 `python -m pytest tests/` | 6 条（UI；具体通过数以你实跑为准） | 否，夜间 |

> 上表“已登记的结果”引用的是各 lab 报告和 `run.log` 的既有数据，不是本次 CI 的运行结果；
> 本次 CI 的 run 链接和耗时在 §3.4–§3.6 填。

### 3.2 测试金字塔

详见 [`pyramid.md`](pyramid.md)。核心数字：

- 单测 **51**（lab1 18 + lab3 13 + lab4 20）；
- 接口 **20**（lab5，其中 TC-20 已知失败，主干跑 19）；
- UI **6**（lab8，夜间跑）；
- **51 : 20 : 6 = 66.2% : 26.0% : 7.8%**，主干每次 70 条（51 + 19），夜间 6 条。

**合理性判断**：方向是“单测 > 接口 > UI”，没有倒金字塔；但接口层 26% 偏高、单测/接口只有 2.55 : 1，
原因是本仓库有一整节 lab5 专门做接口测试，且 lab1–lab5 范围内被测试抓到的真实缺陷 F17 只能在接口层抓到；UI 压到 7.8% 是因为它最慢最不稳。
详见 `pyramid.md` §4。

### 3.3 workflow 设计

主干文件：`.github/workflows/test.yml`。

**触发**

```yaml
on:
  push:
  pull_request:
  workflow_dispatch:
```

- `push` 与 `pull_request` 都触发；`workflow_dispatch` 只是方便手动重跑。
- `concurrency` 按“PR 号或 ref”分组，同一分支连续 push 会取消旧运行，避免旧提交占着 runner。

**两个 job**

| job | 跑什么 | 关键设计 |
|---|---|---|
| `unit` | lab1 `tests/test_price_work.py`；lab3 `tests/`；lab4 `tests/` | 三个 lab 各自 `working-directory`，各自生成 JUnit XML；不加 `-q`（`pytest.ini` 已有 `addopts = -q`，再加会变成 `-qq` 隐藏 `X passed` 汇总行） |
| `api` | lab5 `tests/`，`--deselect "tests/test_api.py::test_create_order_amount_rounds_half_up"` | 先 `nohup python app/api.py &`，再轮询 `http://127.0.0.1:5050/api/products`，最多 30 秒；未起来就 `exit 1`，不把“连不上”误判成测试通过 |

**为什么 lab1 不跑整个 `tests/`**

- `test_price.py`：13 条与 `test_price_work.py` 重复；
- `test_ai.py`：`from price import ...` 在 lab1 目录下会 `ModuleNotFoundError`（应为 `from app.price import ...`）；
- 直接 `pytest tests/` 会把这些一起收进来，统计和失败原因都会被污染。

**为什么 lab5 要 `--deselect` TC-20**

- TC-20 `test_create_order_amount_rounds_half_up` 断言 `0.125 × 1` 按 `ROUND_HALF_UP` 应为 `0.13`，
  实际 `api.py` 用 Python `round` 得到 `0.12`；这是 lab5 已经抓到的真缺陷 F17。
- lab9 不允许改 `app/`，如果留在主干，流水线会**永远红**，失去门禁意义。
- 所以主干先隔离 19 条；TC-20 留在 lab5 的 `run.log` 作为缺陷证据，修复 F17 时删掉 `--deselect` 再回归。
- 注意：这是“已知缺陷隔离”，不是“失败就忽略”；隔离的 nodeid 写死在 workflow 里，新增的失败不会被吞。

**没有哪些东西（反例清单）**

- 没有 `|| true`、`continue-on-error`、`|| exit 0`；
- 没有只跑 `echo` 不跑 pytest；
- 没有在测试失败后继续合并的“只告警”模式；
- 没有把“环境连不上”当成测试通过：Flask 起不来时 `exit 1`，pytest 也因 fixture 失败而红。

**阻断合并（不是只告警）**

GitHub 侧设置（二选一，按仓库界面实际入口）：

1. `Settings → Branches → Add branch protection rule`，分支模式 `main`；
2. 或 `Settings → Rules → Rulesets → New branch ruleset`，目标 `main`。

必须勾选：

- **Require status checks to pass before merging**；
- 搜索并选中本 workflow 的 `unit` 和 `api` 两个 job；
- 建议勾选 **Require branches to be up to date before merging**（避免“旧绿”合并）。

配置后，PR 上 `unit` 或 `api` 失败时，Merge 按钮会被禁用/提示“Required statuses must pass”。
【待填：粘贴分支保护配置页截图文件名或设置页链接；并写清你选的是 Branch protection 还是 Ruleset】

**缓存键**

`unit` 和 `api` 都使用：

```yaml
key: ${{ runner.os }}-py${{ env.PYTHON_VERSION }}-pip-${{ hashFiles('lab_kit/lab1/requirements.txt', 'lab_kit/lab3/requirements.txt', 'lab_kit/lab4/requirements.txt', 'lab_kit/lab5/requirements.txt') }}
restore-keys: |
  ${{ runner.os }}-py${{ env.PYTHON_VERSION }}-pip-
```

- 缓存的是 pip 的下载缓存 `~/.cache/pip`，不是已安装的 `site-packages`；
- 键的组成：**操作系统 + Python 版本 + 四个 `requirements.txt` 的内容哈希**。依赖变了哈希就变，旧缓存自动失效；
- `restore-keys` 只做前缀兜底：精确键没命中时，才尝试同 OS / 同 Python 的旧缓存；
- 因为 pip 缓存只省下载、不省 `pip install` 的安装过程，所以单看缓存收益可能只有几秒；真正更大的收益来自 **`unit`/`api` 并行**。

**结果可见性**

- 每个 lab 的 pytest 都带 `--junitxml="$GITHUB_WORKSPACE/reports/xxx.xml"`；
- `if: always()` 上传 artifact（`junit-unit`、`junit-api`），失败时也能拿到 XML；
- `api` job 失败时额外打印 `$RUNNER_TEMP/lab5_api.log`，区分“服务没起来”和“断言失败”；
- PR 页面能看到 `unit` / `api` 两个 check 的绿/红与日志。

### 3.4 触发与阻断验证

| 验证项 | 操作 | run 链接 | 结果 | 证据 |
|---|---|---|---|---|
| push 能触发 | 提交并 `git push origin main` | 【待填】 | 【待填：unit/api 是否都跑】 | Actions 页面 |
| PR 能触发 | 从分支开 PR 到 `main` | 【待填】 | 【待填】 | PR 的 Checks 区 |
| 失败能阻断合并 | 故意改错一条断言后开/更新 PR | 【待填】 | 【待填：Merge 是否被禁用/提示】 | 【待填：截图或设置页】 |
| 修复后转绿 | 恢复断言并 push | 【待填】 | 【待填：unit/api 绿】 | Actions 页面 |

> 【待填：把“失败阻断”那次 PR 的 Checks 区域截图/日志摘录放在这里；只贴链接不够，至少保留一条明确的
> `Required statuses must pass` 或 `Merging is blocked` 提示】
> 如果仓库是 Private，老师打不开 run 链接；请把日志摘录/截图附在本报告里，或把仓库设为 Public。

### 3.5 一次真实失败构建（故意改错断言）

> 这是**刻意注入的失败**，用来证明流水线会红、且失败点能定位到断言；它不是 lab5 F17 那个真缺陷。
> lab5 F17 的失败证据在 lab5 自己的 `run.log`，本实验不重复制造。

**步骤**

1. 从 `main` 建分支：`git checkout -b ci/demo-fail`；
2. 在编辑器里把 `lab_kit/lab1/tests/test_price_work.py` 第 55 行
   `assert calc_tax(100, "general") == pytest.approx(13.00)` 改成 `pytest.approx(13.01)`；
3. `git add lab_kit/lab1/tests/test_price_work.py && git commit -m "ci: 故意改错断言，验证阻断"`；
4. `git push -u origin ci/demo-fail`，在 GitHub 开 PR；
5. 等 `unit` 红，复制 run 链接和日志；
6. 把断言改回 `13.00`，commit、push，等 `unit`/`api` 转绿；
7. 记录“失败 → 修复 → 转绿”的 run 链接与提交号。

**失败信息（原样摘录）**

```text
【待填：从 Actions 的 unit job 日志里复制失败段，至少包含：】
【1) 失败命令所在的 step（lab1 单元测试）；】
【2) FAILED tests/test_price_work.py::TestCalcTax::test_general；】
【3) 断言对比，例如 assert 13.0 == 13.01 ± ...；】
【4) 不要手抄成“11 passed 1 failed”这种只有结论的摘要】
```

- 失败因哪条断言：【待填：`tests/test_price_work.py` 第 55 行 `TestCalcTax::test_general`】
- 失败提交：【待填：commit hash / PR 链接】
- 修复提交：【待填：commit hash；把 13.01 改回 13.00】
- 转绿 run：【待填：run 链接】

**这说明什么**：`unit` job 的退出码来自 pytest，pytest 失败 → step 失败 → job 失败 → 分支保护检查失败 → 合并被阻断；
修复后重新触发，pytest 退出码为 0，job 变绿。整个过程没有 `|| true`。

### 3.6 缓存 / 并行前后耗时

在同一个仓库、同一份测试下，用 v1/v2 两个 workflow 版本、三次运行对比（R1 是 v1，R2/R3 是 v2）：

| 轮次 | 版本/结构 | 缓存 | 运行链接 | 总耗时 | unit job | api job | 备注 |
|---|---|---|---|---:|---:|---:|---|
| R1 | **v1 基线**：单个 job 串行跑 lab1→lab5，无缓存 | 无 | 【待填】 | 【待填：__m__s】 | — | — | 见 `workflow_v1_baseline.yml` |
| R2 | **v2 优化**：`unit` + `api` 两个 job 并行，加 pip 缓存 | 第一次（miss） | 【待填】 | 【待填：__m__s】 | 【待填】 | 【待填】 | 首次缓存未命中 |
| R3 | v2 再跑一次（同依赖） | 命中 | 【待填】 | 【待填：__m__s】 | 【待填】 | 【待填】 | 看 “Cache restored from key” |

**怎么读数字**

- “总耗时”取 Actions run 页面顶部/运行摘要里的总时长；job 耗时取每个 job 左侧或摘要里的 Duration；
- 缓存命中/未命中看 `Cache restored from key: ...` / `Cache not found for input keys: ...`；
- 不要只写“变快了”，要写**前后各多少秒、哪一轮是冷缓存、哪一轮是命中**；
- 本仓库测试本身只有几秒，CI 耗时主要花在 runner 启动和 `pip install`，所以绝对差值不会像示例的“4m10s → 1m35s”那么大；
  如果 R3 只快了几秒，如实写几秒，并说明“测试量小、收益主要来自并行，不是缓存”。

**缓存键定法**：见 §3.3；一句话——`OS + Python 版本 + requirements 内容哈希`，依赖变则失效，前缀只兜底。

### 3.7 不放进主干流水线的测试

| 测试 | 数量 | 为什么不进主干 | 改在什么时机跑 |
|---|---:|---|---|
| lab8 UI `tests/test_ui.py` | 6 | 需要真实浏览器/Playwright，启动与等待慢，选择器和时序敏感，容易抖 | `.github/workflows/nightly.yml`：每周一 02:30（北京时间）+ 手动 `workflow_dispatch` |
| lab5 TC-20 `test_create_order_amount_rounds_half_up` | 1 | 已知 F17 缺陷（规格 `ROUND_HALF_UP`，实现 `round`），lab9 不能改 `app/`，放主干会永远红 | 修 F17 时手动跑；修好后删掉 `--deselect` 再回归 |
| lab7 `tests/test_bank.py` | 5（修 BUG-01 后仍 3 失败） | 缺陷实验的基线就是红的，不是稳定回归集 | 修 BUG-02/BUG-03 时在 `fix/` 分支手动跑 |
| lab1 `tests/test_ai.py` | 23 | 当前 `from price import` 收集失败；内容与工作副本重复 | 改成 `from app.price import` 并去重后再纳入 |
| lab1 `tests/test_price.py` | 13 | 与 `test_price_work.py` 重复，避免重复计数 | 只作基线对照，不跑 |
| lab6 `load.py` | — | 压测，每轮 60 秒，不是功能门禁 | 单独的性能实验/夜间任务，只压 `127.0.0.1:5001` |
| lab2 设计表 | 0 | 纯纸面，没有可执行测试 | 人工评审/答辩 |

> 本仓库没有“真机”测试；UI 层需要的是桌面浏览器，不是手机。若以后加移动端真机测试，应按同样原则放到设备农场/夜间任务，不进 PR 门禁。

### 3.8 已知缺陷 TC-20 的处置

| 项 | 内容 |
|---|---|
| 缺陷 | lab5 F17：`amount` 要求 `ROUND_HALF_UP` 保留 2 位，`0.125 × 1` 应为 `0.13`，实际 `round()` 返回 `0.12` |
| 证据 | `lab_kit/lab5/run.log` 中 `test_create_order_amount_rounds_half_up` 的失败；`lab5/report.md` 的缺陷章节 |
| 主干的处理 | `test.yml` 的 `lab5 接口测试` step 使用 `--deselect "tests/test_api.py::test_create_order_amount_rounds_half_up"` |
| 为什么不修 | lab9 的硬规矩是不改 `app/`；F17 的修复属于 lab7 式缺陷修复流程 |
| 修好后的动作 | 删除 `--deselect`，CI 应直接跑 20 条且全绿；同时更新 `pyramid.md` 的“主干 70 条”为 71 条 |

## 4. 结论与判断

**这次实验真正让我明白的是：CI 的价值不是“多跑一遍测试”，而是把‘我以为能过’变成‘不通过就不能合并’，并且把失败定位到具体层、具体断言。**

【待填：补一句你本次实测的判断，至少引用一个数字或一次失败。可选角度：】
- 本地全绿但 CI 红，红在【待填：环境/启动/依赖/断言】，说明【待填】；
- 并行/缓存把总耗时从【待填】降到【待填】，但真正省时间的是【待填】；
- 测试金字塔在本仓库是 51:20:6，接口层偏厚是因为【待填】。

## 5. 问题、卡点与归因

> 下表前 3 行是从文件和既有 `run.log` 里能确认的；第 4–6 行是**设计时预判**的，已标【预判】，
> 运行后如果没发生就删掉，发生了再把“怎么确认”改成你的真实日志；不要把它们当成已经发生的事。

| 问题 | 我一开始以为 | 真正原因 | 怎么确认的 |
|---|---|---|---|
| `lab1/tests/test_ai.py` 让 `pytest tests/` 收集失败 | 以为是 pytest 环境坏了 | 文件里写的是 `from price import ...`，lab1 没有 `price.py`，只有 `app/price.py` | 读文件第 2 行；与 `tests/test_price_work.py` 的 `from app.price import ...` 对照；CI 改为显式指定 `test_price_work.py` |
| lab5 有一条永远失败的用例 | 以为是 CI 配置/启动问题 | 是 lab5 已抓到的 F17 真缺陷：规格 `ROUND_HALF_UP` 与 `round()` 不一致 | `lab5/run.log` 的 `Decimal('0.12') == Decimal('0.13')`；`lab5/report.md` 缺陷章节 |
| `pytest` 没有 `X passed` 汇总行 | 以为测试没跑完 | `pytest.ini` 已有 `addopts = -q`，命令行再加 `-q` 变成 `-qq` | 对照 `pytest.ini` 与命令行；CI 命令不再加 `-q`，改用 `--junitxml` 留结果 |
| 【预判】lab5 测试报“服务未启动” | 以为测试代码错了 | CI 里 Flask 还没 ready 就跑了 pytest | 起服务后轮询 `/api/products`，最多 30 秒；`api` job 失败时打印 `$RUNNER_TEMP/lab5_api.log` |
| 【预判】第一次 v2 缓存没命中 | 以为缓存写错了 | 第一次运行没有可用的精确键，属正常冷启动 | 看日志 `Cache not found for input keys`；同依赖再跑一次看 `Cache restored from key` |
| 【预判】PR 红了但按钮还能点 | 以为 GitHub 会自动阻断 | 没开分支保护时，Actions 红只是提示，不是门禁 | 在 `Settings → Branches/Rules` 勾选 Require status checks，选中 `unit`、`api` 后再开 PR 验证 |
| 【待填：你实际遇到的其它问题】 | 【待填】 | 【待填】 | 【待填】 |

## 6. AI 使用记录

> 本实验至少保留 3 轮；下面第 1 轮是本次方案设计的真实记录，第 2、3 轮请在跑 CI 时按实际补。
> 没有用 AI 的轮次也要写“为什么没用 / 自己查了什么”；整节留空按未完成处理。

| 轮次 | 我的提示词（原样） | AI 原始输出（关键部分） | 我改了什么、为什么 | 我怎么核对的 |
|---|---|---|---|---|
| 1 | 阅读agent5.md文件以及lab9文件夹中的文件，告诉我需要动用哪几个文件以完成实验九（lab9实验）。帮我填好report.md文件中可以填好的部分，不需要你运行代码，然后指导我完成lab9实验（即把每一步精准的步骤和代码写出来，把report.md 中结果填写的部分留空）【实验九 自动化接进流水线】lab9：把 lab1–lab5 的测试接进 CI（GitHub Actions 或本机 act 均可），要求能触发、能阻断、能看结果。交：.github/workflows/test.yml + pyramid.md + run 链接/日志摘录 + report.md。评分要点：①测试金字塔分层说清并给出本仓库三层实际比例（单测 : 接口 : UI），比例不合理要解释为什么；②workflow 按 push 与 pull_request 触发，测试失败即阻断合并（不是只告警）；③给出一次真实失败构建的日志摘录，指出失败因哪条断言、修复后转绿；④缓存或并行带来的耗时变化有前后数字（如 4m10s → 1m35s），并说明缓存键怎么定；⑤列出哪些测试不放进主干流水线（慢、不稳定、需真机），说明改用什么时机跑。 | 指出 `lab9` 目录现有的是另一版“审 AI”任务；给出 `unit`/`api` 两个 job；lab1 只跑 `test_price_work.py`；lab5 用 `--deselect` 隔离 TC-20；缓存键用 OS + Python + requirements 哈希；lab8 走夜间；报告按评分点组织。 | 采纳：显式指定 lab1 文件、隔离 TC-20、用 `--deselect` 而不是吞掉失败、缓存键设计、分支保护要求。未采纳：没有把所有 `tests/` 直接丢给 pytest（会收进坏导入/重复用例）；没有修改 lab9 自带的审 AI 文件。 | 逐条对照 `lab1/tests/test_ai.py` 的 import、`lab5/run.log` 的 F17 失败、`pytest.ini` 的 `addopts`、`.gitignore` 的忽略项；具体 CI 结果以 §3.4–§3.6 的 run 链接为准。 |
| 2 | 【待填：例如“为什么 GitHub Actions 的 unit job 在 lab1 收集测试时失败？帮我分清楚是用例问题、环境问题还是 workflow 问题”】 | 【待填：粘贴 AI 关键输出】 | 【待填：采纳/不采纳，改了什么】 | 【待填：你怎么核对，例如看 Actions 日志、对照文件、本地复跑】 |
| 3 | 【待填：例如“缓存键为什么要包含 requirements 的 hash？如果只按 Python 版本会怎样？”】 | 【待填】 | 【待填】 | 【待填】 |

## 7. 自评

| 评分要点 | 做到了吗 | 证据在哪（小节/文件/行） |
|---|---|---|
| ① 测试金字塔分层说清，并给出本仓库三层实际比例；比例不合理要解释 | 【待填：是/部分/否】 | `pyramid.md` §1–§4；本报告 §3.2；比例 51:20:6 = 66.2%:26.0%:7.8% |
| ② workflow 按 `push` 与 `pull_request` 触发，测试失败即阻断合并（不是只告警） | 【待填】 | `.github/workflows/test.yml` 的 `on:`；§3.3；§3.4 的分支保护与阻断验证 |
| ③ 给出一次真实失败构建的日志摘录，指出失败因哪条断言，修复后转绿 | 【待填】 | §3.5；失败断言 `tests/test_price_work.py::TestCalcTax::test_general`；run 链接【待填】 |
| ④ 缓存或并行带来的耗时变化有前后数字，并说明缓存键怎么定 | 【待填】 | §3.6 的 R1–R3 表；§3.3 的缓存键；Actions 的 Cache restored/miss 日志 |
| ⑤ 列出哪些测试不放进主干（慢/不稳定/需真机），说明改用什么时机跑 | 【待填】 | §3.7 表；`pyramid.md` §5；`nightly.yml` |
| ⑥ 文件完整、没有吞失败、`app/` 未改 | 【待填】 | `git status` / `git diff --stat`；workflow 中无吞失败语句、无 `continue-on-error`；§2.2 |

**我给自己打的分**：【待填：_/100】，扣分原因：【待填】。

## 8. 附录

- **附录 A**：`.github/workflows/test.yml`（主干）、`.github/workflows/nightly.yml`（夜间）
- **附录 B**：`lab_kit/lab9/pyramid.md`（分层与比例）
- **附录 C**：`lab_kit/lab9/GUIDE.md`（逐步操作、v1/v2 对比、排错）
- **附录 D**：run 链接与日志摘录：【待填：失败 run / 修复后 run / PR / 分支保护设置】
- **附录 E**：若平台要求原始 `run.log`：`run_failed.log` / `run_green.log`（由 Actions 日志下载后原样保存，不改正文）

### 提交前检查清单

- [ ] `.github/workflows/test.yml` 已推到 GitHub，且 push 与 PR 都触发过；
- [ ] 分支保护已勾选 `unit` 和 `api`，失败 PR 的 Merge 被阻断；
- [ ] §3.5 有真实失败日志摘录（含 `FAILED ...` 与断言对比），并附修复后转绿的 run 链接；
- [ ] §3.6 有 v1/v2 前后数字，写明哪轮缓存命中/未命中；
- [ ] `pyramid.md` 的 51:20:6 与 CI 实际收集数一致；
- [ ] `lab_kit/lab9/report.md` 中所有【待填：…】已替换；
- [ ] 没有修改 lab1/lab3/lab4/lab5/lab8 的 `app/`、`site/`，也没有覆盖 lab9 自带的审 AI 文件；
- [ ] 提交命名：`HW-LAB9_学号_姓名_report.md`（必要时加 `run.log` 或 workflow 附件）。
