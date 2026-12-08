# Uni-Seeker 封存整理 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 關掉 Uni-Seeker 的自動同步排程（加開關，預設關閉），把修正分支合進 main，清理分支和截圖，寫使用指南，全部同步到 GitHub，最後永久停掉 warroom 裡的 uni-seeker 服務和失效的 launchd scanner。

**Architecture:** 後端 `Settings` 新增 `scheduler_enabled`。`main.py` 的 lifespan 依照這個值決定要不要啟動 AutoSyncScheduler 和 13F／警示排程，`job_worker` 不受影響。文件和清理不動程式邏輯。warroom 只把 `services.yaml` 的兩段註解掉。

**Tech Stack:** Python 3.12、FastAPI、pydantic-settings、APScheduler、pytest、Docker Compose、gh CLI、launchd。

**Spec:** `docs/design/2026-12-08-archive-and-use-guide.md`

## Global Constraints

- 環境變數名稱：`UNI_SCHEDULER_ENABLED`。Settings 欄位 `scheduler_enabled: bool = False`。compose 用 `${SCHEDULER_ENABLED:-false}` 帶入。
- 程式碼不新增註解，也不改既有註解。不留註解掉的舊程式碼。
- 實作者先跑 test 和 typecheck，全過才 commit。指令一律用 `&&` 串接。
- 後端檢查（在 `backend/` 下）：`.venv/bin/ruff check app/ tests/ && .venv/bin/ruff format --check app/ tests/ && .venv/bin/mypy app/ && .venv/bin/pytest -q`
- 不直接 push 到 main。每個 PR 都要 GitHub Actions 全綠，**合併前問 Stanley**。
- 刪遠端分支前，清單要給 Stanley 確認。未合併的分支和截圖原檔不可刪。
- warroom repo 只改 `services.yaml` 裡 uni-seeker 的那兩段。現有的未提交變更（`.claude/worktrees/*` 被刪、`.env.warroom.pre-cutover`）不碰。
- commit 訊息結尾加 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`。PR 描述結尾加 `🤖 Generated with [Claude Code](https://claude.com/claude-code)`。

## Review Focus

1. 沒設 `UNI_SCHEDULER_ENABLED` 時要是 False。設成 `true` 時要是 True。這兩種都由 Task 2 的設定測試驗證。
2. 開關關閉時 `job_worker` 照常啟動和停止，回測背景工作不受影響。由 Task 2 的 `test_schedulers_disabled_keeps_job_worker` 驗證。
3. 開關關閉時，關機流程呼叫 `auto_scheduler.stop()`、關掉 f13 排程都不能拋例外。由 Task 2 的 `test_schedulers_disabled_shutdown_is_clean` 驗證。
4. 開關關閉時，`GET /api/v1/sync/scheduler` 回傳 `running: false` 和 `jobs: []`。由 Task 2 的 API 測試驗證。
5. 照指南從乾淨 clone 啟動時，本機 5432、6379、8000 已經被占用。指南要寫處理方法，由 Task 5 實際照做一次來驗證。

## 計畫表

| Batch | 任務 id | 狀態 | 前置依賴 | 預計觸碰（目錄／共用檔） | 獨占資源 | 驗收依賴 | 認領主線 | 卡點 |
|---|---|---|---|---|---|---|---|---|
| A | T1 修正分支 PR 合併 | todo | 無 | 遠端 PR；CI 紅燈時改 `backend/` 的對應檔 | 無 | GitHub Actions | 主線（CI 修正派 Sonnet） | 合併前問 Stanley |
| B | T2 排程開關 | todo | T1 合併 | `backend/app/config.py`、`backend/app/main.py`、`backend/tests/unit/test_scheduler_toggle.py`、`docker-compose.yml`、`docker-compose.prod.yml`、`.env.example` | 無 | 無 | Sonnet 實作、Opus 審查 | — |
| B | T3 截圖整理與 .gitignore | todo | T1 合併 | 根目錄 `*.png`、`docs/images/`、`.gitignore` | 無 | 無 | 主線 | — |
| B | T7 本地分支清理 | todo | T1 合併 | `.git` refs（不碰工作樹） | 無 | 無 | 主線 | — |
| C | T4 使用指南與 README | todo | T2、T3 | `docs/use-guide.md`、`README.md` | 無 | T5 | Sonnet 撰寫、Opus 讀者審查 | — |
| D | T5 指南實跑驗證 | todo | T4 | scratchpad（repo 外） | docker、port 5432/6379/8000/3000 | 無 | 主線 | — |
| E | T6 封存分支 PR 合併 | todo | T5 | 遠端 PR | 無 | GitHub Actions | 主線 | 合併前問 Stanley |
| E | T8 遠端分支清理 | todo | T1 合併 | 遠端 refs | 無 | 無 | 主線 | 清單要 Stanley 確認 |
| F | T9 停 warroom 服務與 launchd | todo | T6 | `warroom/services.yaml` | warroom 重啟 | 無 | Sonnet 改 yaml、Opus 審查、主線重啟 | 合併前問 Stanley |
| G | T10 收尾 | todo | 全部 | `tasks/` | 無 | 無 | 主線 | — |

Batch B 的三個任務可以並行：T2 和 T3 只有 T3 會改 `.gitignore`，T7 只動 refs。T2、T3、T4 都在 `chore/archive-and-use-guide` 這個分支上，所以 T3 在 T2 開分支後、在同一個工作樹裡依序 commit，不分開開 worktree。

---

### Task 1: 修正分支開 PR 與合併

**Files:** 無新檔。CI 紅燈時才修改失敗測試對應的檔案。

- [ ] **Step 1:** 跑 self-review（Skill `self-review`），範圍是 `main..fix/finmind-otc-symbol-and-sync-visibility` 的 5 個 commit。
- [ ] **Step 2:** `gh pr create --base main --head fix/finmind-otc-symbol-and-sync-visibility`，標題 `fix(sync): FinMind OTC data_id + st-notify sync notifications`，描述列出 5 個 commit。
- [ ] **Step 3:** `gh pr checks <n> --watch`，預期全部 pass。
- [ ] **Step 4（紅燈才做）:** 用 `gh run view --log-failed` 讀失敗原因，再對 main 最近一次的 run 跑 `gh run list --branch main --limit 3` 比較。失敗原因在這 5 個 commit 裡，就派 Sonnet 在原分支上修，修完派 Opus 審查。main 也是同樣的失敗，就停下來回報 Stanley。
- [ ] **Step 5:** 問 Stanley 是否合併。同意後跑 `gh pr merge <n> --squash`，再 `git checkout main && git pull --ff-only`。

### Task 2: 排程開關

**Files:**
- Modify: `backend/app/config.py`（`model_config` 之前加欄位）
- Modify: `backend/app/main.py:33-57`（lifespan）
- Modify: `docker-compose.yml`、`docker-compose.prod.yml`（backend `environment:`）
- Modify: `.env.example`（`# Backend` 區塊）
- Create: `backend/tests/unit/test_scheduler_toggle.py`

**Interfaces:**
- Produces: `Settings.scheduler_enabled: bool = False`。在 `app/main.py` 新增 `@asynccontextmanager async def run_schedulers(enabled: bool) -> AsyncIterator[None]`：`enabled=True` 時啟動 `auto_scheduler`，進入 `f13_lifespan_scheduler()`，結束時停掉 `auto_scheduler`；`enabled=False` 時直接 yield，什麼都不啟動。lifespan 改成 `async with run_schedulers(settings.scheduler_enabled): yield`，`job_worker.start()/stop()` 放在這個區塊外面。

- [ ] **Step 0:** 從新的 main 開分支：`git checkout main && git pull --ff-only && git checkout -b chore/archive-and-use-guide`。
- [ ] **Step 1: 寫會失敗的測試** `backend/tests/unit/test_scheduler_toggle.py`
  - `test_scheduler_enabled_defaults_false`：在 `monkeypatch.delenv("UNI_SCHEDULER_ENABLED", raising=False)` 的狀態下，`Settings(_env_file=None).scheduler_enabled is False`。
  - `test_scheduler_enabled_reads_env`：`monkeypatch.setenv("UNI_SCHEDULER_ENABLED", "true")` 後，`Settings(_env_file=None).scheduler_enabled is True`。
  - `test_run_schedulers_disabled_starts_nothing`（async）：在 `async with run_schedulers(False):` 區塊內，斷言 `main.auto_scheduler.is_running is False` 且 `app.scheduler.get_scheduler().running is False`。
  - `test_run_schedulers_enabled_starts_both`（async）：在 `async with run_schedulers(True):` 區塊內，兩者都是 True；離開區塊後兩者都是 False。
  - `test_schedulers_disabled_shutdown_is_clean`（async）：`run_schedulers(False)` 正常進入和離開，不拋例外。
  - `test_schedulers_disabled_keeps_job_worker`（async）：把 `main.job_worker` 的 `start`、`stop` 換成 `AsyncMock`，`configure_logging`、`init_sentry`、`app.cache.close_redis` 換成 no-op，設 `settings.scheduler_enabled=False`，跑完 `async with main.lifespan(app):`。斷言 `start.await_count == 1`、`stop.await_count == 1`，`auto_scheduler.is_running is False`。
  - `test_sync_scheduler_status_when_disabled`（async）：直接 await `app.api.v1.sync.get_scheduler_status()`，在 auto_scheduler 沒啟動時回傳 `running is False` 且 `jobs == []`。
- [ ] **Step 2:** `cd backend && .venv/bin/pytest tests/unit/test_scheduler_toggle.py -q`。預期失敗，錯誤是 `scheduler_enabled` 或 `run_schedulers` 不存在。
- [ ] **Step 3:** 在 config.py 加 `scheduler_enabled: bool = False`，在 main.py 實作 `run_schedulers` 並改寫 lifespan，照 Interfaces 的規格。
- [ ] **Step 4:** compose 兩個檔的 backend `environment:` 都加 `UNI_SCHEDULER_ENABLED: ${SCHEDULER_ENABLED:-false}`。`.env.example` 的 `UNI_JWT_SECRET_KEY=` 那行下面加 `UNI_SCHEDULER_ENABLED=false`。
- [ ] **Step 5:** 跑完整的後端檢查（Global Constraints 那一行），預期全部通過。
- [ ] **Step 6:** `docker compose -f docker-compose.yml config >/dev/null && docker compose -f docker-compose.prod.yml config >/dev/null`。prod 檔需要的變數用 `.env.example` 帶入。預期 exit 0。
- [ ] **Step 7:** Commit `feat(scheduler): gate background schedulers behind UNI_SCHEDULER_ENABLED`。
- [ ] **Step 8:** 派 Opus medium 審查，重點檢查 Review Focus 1–4 和 diff 有沒有新增註解。

### Task 3: 截圖整理與 .gitignore

**Files:** Modify `.gitignore`；Create `docs/images/*.png`（3～6 張）；搬移根目錄 `*.png`。

- [ ] **Step 1:** `mkdir -p ~/stanley-project/archive/uni-seeker-screenshots/2026-12-08`。搬移前記下 `ls *.png | wc -l`，預期 72。
- [ ] **Step 2:** 從截圖裡挑出能代表目前頁面的幾張（首頁、個股、篩選、回測、三大法人、持股），`cp` 到 `docs/images/`，用功能命名，例如 `home.png`。
- [ ] **Step 3:** `mv ./*.png ~/stanley-project/archive/uni-seeker-screenshots/2026-12-08/`。驗證：封存資料夾有 72 張，根目錄 `ls *.png` 沒有結果。
- [ ] **Step 4:** `.gitignore` 加兩行：`backend/data/` 和 `!docs/images/*.png`。驗證：`git check-ignore docs/images/home.png` 沒有輸出，`git status --short` 不再出現 `backend/data/`。
- [ ] **Step 5:** Commit `chore: archive root screenshots and ignore runtime data`。

### Task 4: 使用指南與 README

**Files:** Create `docs/use-guide.md`；Modify `README.md`。

**Interfaces:**
- Consumes: T2 的 `UNI_SCHEDULER_ENABLED`／`SCHEDULER_ENABLED`；T3 的 `docs/images/*.png`。

- [ ] **Step 1:** 撰寫者先載入 Skill `tech-doc`（Write 模式）。
- [ ] **Step 2:** 寫 `docs/use-guide.md`，中文，讀者是半年後的 Stanley。章節固定如下：
  1. 這是什麼（含架構圖）
  2. 目前狀態（2026-12-08 已封存，排程關閉，warroom 已移除）
  3. 前置需求（兩個 repo 並排放、AAE rev `d0078f2`、GitHub SSH key、Docker、Python 3.12、Node）
  4. 啟動方式：docker compose，含 port 被占用時的處理和建立 `.env`
  5. 啟動方式：本機開發
  6. 啟動方式：重新放回 warroom（取消註解的步驟）
  7. 環境變數與 API key 一覽表：變數、用途、去哪裡拿、必填或選填
  8. 功能導覽：每個前端頁面做什麼、對應哪些 API、需要哪些資料集
  9. 資料：手動同步（`POST /api/v1/sync/run/{task}`、`/run-all`）、從零灌資料、資料集健康度 endpoint
  10. 重新打開排程（`UNI_SCHEDULER_ENABLED=true`，各個 job 的時間表）
  11. 通知（st-notify；docker 模式下不會發）
  12. 常見問題
  13. 分支與 PR 狀態

  功能清單以 `backend/app/api/v1/router.py` 和 `frontend/src/app/*` 的實際內容為準，每一項都要附來源檔案路徑。
- [ ] **Step 3:** 更新 `README.md`：中英兩段的 Features 表補齊到現況；Quick Start 改成指向 `docs/use-guide.md`；新增「文件導覽」段，列出 `docs/use-guide.md`、`docs/design/2026-12-08-archive-and-use-guide.md` 和既有的主要 docs。
- [ ] **Step 4:** 跑 tech-doc 的 checklist 自審，再派 Opus medium 當讀者審查一輪。嚴重問題修完才算通過。
- [ ] **Step 5:** Commit `docs: add use guide and refresh README`。設計文件、計畫、`tasks/` 一起 commit：`docs: add archive design, plan and task record`。

### Task 5: 指南實跑驗證

- [ ] **Step 1:** 在 scratchpad 建 `verify/`，在裡面 `git clone --branch chore/archive-and-use-guide /Users/stanley/stanley-project/Uni-Seeker Uni-Seeker`，再 `git clone` AAE 並 `git checkout d0078f2`。目錄結構照指南。
- [ ] **Step 2:** 只照 `docs/use-guide.md` 第 4 節的指令操作，包含 port 被占用時的處理。指南有缺漏或寫錯，就回 T4 修正，修完重跑這一步。
- [ ] **Step 3:** 驗證 `curl -s -o /dev/null -w '%{http_code}' http://localhost:<backend-port>/api/openapi.json` 回 `200`，前端首頁回 `200`，`/api/v1/sync/scheduler` 回 `"running":false`。
- [ ] **Step 4:** 跑 `docker compose down -v`，刪掉 scratchpad 的 `verify/`。把指令輸出原文記進任務檔的「證據」段。

### Task 6: 封存分支 PR 合併

- [ ] **Step 1:** 跑 self-review → `git push -u origin chore/archive-and-use-guide` → `gh pr create`，描述附修正前後差異和實際輸出（放在 `<details>` 裡）。
- [ ] **Step 2:** `gh pr checks <n> --watch`，預期全部綠燈。紅燈的處理方式照 T1 Step 4。
- [ ] **Step 3:** 問 Stanley 是否合併，同意後 squash merge，並 `git pull`。

### Task 7: 本地分支清理

- [ ] **Step 1:** 產生候選清單，條件是下面兩項之一：(a) `git branch --merged main`，排除 `main` 和目前所在分支；(b) `gh pr list --state merged --limit 500 --json headRefName,headRefOid`，而且本地分支的 `git rev-parse <b>` 等於該 PR 的 `headRefOid`。
- [ ] **Step 2:** 用 `git branch -D` 刪掉候選清單裡的分支。保留的分支和保留原因（沒有 MERGED PR、或 SHA 不符）寫進任務檔。
- [ ] **Step 3:** 驗證：刪除前後 `git branch | wc -l` 的數字都記下來；被刪的分支在 `origin/` 上還存在，或已確認合併。

### Task 8: 遠端分支清理

- [ ] **Step 1:** 跑 `git fetch --prune`，候選條件是 `origin/<b>` 的 SHA 等於 MERGED PR 的 `headRefOid`，排除 `main`。
- [ ] **Step 2:** 把清單和數量給 Stanley 確認。
- [ ] **Step 3:** 確認後 `git push origin --delete <b...>`，前後 `git branch -r | wc -l` 都記錄下來。

### Task 9: 停 warroom 服務與 launchd

**Files:** Modify `/Users/stanley/stanley-project/warroom/services.yaml:110-128`

- [ ] **Step 1:** 在 warroom 從 main 開分支 `chore/retire-uni-seeker`。把 `uni-seeker-backend`、`uni-seeker-frontend` 兩段改成註解，上方加說明：停用日期 2026-12-08、原因、還原步驟。格式照 `services.yaml:34-38` 的 bitfinex 段。這是設定檔的停用說明，不是程式碼註解。
- [ ] **Step 2:** `.venv/bin/python -c "import yaml;yaml.safe_load(open('services.yaml'))"`，預期 exit 0。warroom 有測試的話也一起跑。
- [ ] **Step 3:** 派 Opus 審查，跑 self-review，push 並開 PR。問 Stanley 是否合併，同意後合併並 pull。
- [ ] **Step 4:** 先在 warroom UI 停掉這兩個服務，或用 `POST /service/{name}/stop`。再 `launchctl kickstart -k gui/$(id -u)/com.stanley.warroom`。驗證：`curl -s http://127.0.0.1:7777/` 不再出現 uni-seeker；`lsof -iTCP:8000 -iTCP:3001 -sTCP:LISTEN` 沒有 uvicorn 或 next。
- [ ] **Step 5:** `launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.stanley.twse-stock-scanner.plist`。驗證：`launchctl list | grep twse-stock-scanner` 沒有結果，`wc -l launcher.err` 隔 2 分鐘再看，行數不變。plist 還在。

### Task 10: 收尾

- [ ] 任務檔的驗證清單全部打勾，每一項附證據。跑 Retro Gate，更新 `tasks/INDEX.md`。在任務檔寫 `verify` 轉 `done`，再提交一個小 PR，或在 T6 之後補 commit，依當時狀態決定。
