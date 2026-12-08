# Uni-Seeker 封存整理與使用指南 — 設計

- 日期：2026-12-08
- 狀態：草稿，待 Stanley 核准（已經過 builder check，問題都已回答）
- 任務紀錄：`tasks/2026-12-08-archive-and-use-guide.md`

## 1. 為什麼做

Stanley 判斷目前排程收的資料已經沒用，想把 Uni-Seeker 收起來。之後要用時，照一份指南就能重新跑起來。整理結果（程式、設計文件、使用指南）全部同步到 GitHub `stanleyoho/Uni-Seeker`。

Stanley 在 2026-12-08 選了方案 A「收起來、以後能重新跑」。

## 2. 現況（2026-12-08 實查）

| 項目 | 現況 | 證據 |
|---|---|---|
| 同步排程 | 後端啟動時一定會啟動兩組 APScheduler | `backend/app/main.py:49` `auto_scheduler.start()`；`main.py:54` `async with f13_lifespan_scheduler()` |
| 排程內容 | AutoSyncScheduler（Asia/Taipei）有 5 個工作：catchup_sync 每 2h、daily_sync 17:30、tw_institutional_postclose 17:35、etf_nav_sync 17:35、best_four_point_scan 17:40 | `GET http://127.0.0.1:8000/api/v1/sync/scheduler` 回傳 `"running":true` 加上這 5 個 id |
| 13F／警示排程 | `app/scheduler` 有 4 個工作：13f_pro_daily、13f_basic_weekly、alerts_pro_hourly、alerts_basic_six_hourly | `backend/app/scheduler/__init__.py` `register_jobs`。執行中狀態未驗證：上面那個 API 不會列出這組 |
| 執行方式 | warroom 用 daemon 形式跑 `uni-seeker-backend`（uvicorn :8000，PID 2207）和 `uni-seeker-frontend`（next dev :3001） | `warroom/services.yaml:113-126`；warroom Overview 頁顯示這兩個都是 running |
| 設定機制 | pydantic-settings，`env_prefix="UNI_"`，`env_file=".env"` | `backend/app/config.py:134` |
| 未合併分支 | `fix/finmind-otc-symbol-and-sync-visibility` 比 main 多 5 個 commit，已推上遠端，沒有開 PR | `git log main..HEAD`；`git rev-list --left-right --count origin/...HEAD` 結果是 `0 0` |
| 分支數 | 本地 112 個、遠端 131 個。照 `git --merged`：本地已合併 31、未合併 80；遠端已合併 29、未合併 100。大量 PR 是 squash 合併，所以 git 的祖先判斷會低估「已合併」 | `git branch --merged main` 等指令 |
| 截圖 | 根目錄有 72 張 PNG，被 `.gitignore:40` 的 `*.png` 擋住，沒進版控 | `ls *.png \| wc -l`；`git ls-files '*.png'` |
| README | 功能表只寫到 Phase 5，後來加的 13F、四大買賣點、持股、ETF 套利、三大法人等都沒寫進去 | `README.md` Features 表；`backend/app/api/v1/` 有 40 多個模組 |
| 建置依賴 | backend 映像要從上層目錄建置，而且需要旁邊放 `adaptive-alpha-engine` repo（私有，rev `d0078f2`，用 SSH 存取）。只 clone Uni-Seeker 建不起來。st-notify 是公開 repo | `docker-compose.yml:31` `context: ..`；`backend/Dockerfile:38-39`；`backend/pyproject.toml:55-60`；本機 `../adaptive-alpha-engine` 存在 |
| 狀態 API 的範圍 | `/sync/scheduler` 只回報 AutoSyncScheduler 的狀態，不含 13F／警示排程 | `backend/app/api/v1/sync.py:136-142` |
| warroom 停止的效果 | 只按停止的話，warroom 重啟時會自動把服務拉起來；要把設定註解掉才不會 | `warroom/services.yaml:34-37` 的註解 |
| CI 金鑰 | backend-ci、e2e、external-api-smoke 三個 workflow 要用 `secrets.AAE_DEPLOY_KEY` | `.github/workflows/backend-ci.yml:61` 等 |
| 其他專案的 launchd | `com.stanley.twse-stock-scanner` 跑的是 `2026-finance-unicorn/scripts/local_eod_scheduler.py`，它的 SQLite 已不存在，每 60 秒失敗一次 | plist 內容；`launcher.err` 共 10577 行，內容是 `unable to open database file` |

## 3. 目標

1. **排程開關**：新增設定 `scheduler_enabled: bool = False`，環境變數是 `UNI_SCHEDULER_ENABLED`。
   - 預設關閉。關閉時 `main.py` 的 lifespan 不啟動 AutoSyncScheduler，也不啟動 13F／警示排程。
   - `job_worker` 不受影響，回測等背景工作照常運作。
   - 手動同步 API（`POST /api/v1/sync/run/{task}`、`/run-all`）照常可用。
   - `GET /api/v1/sync/scheduler` 要如實回報 `running: false`。
   - `docker-compose.yml`、`docker-compose.prod.yml` 的 backend 要把這個變數傳進去（預設 false），`.env.example` 也要加上這一項。
2. **合併修正分支**：為 `fix/finmind-otc-symbol-and-sync-visibility` 開 PR 到 main。GitHub Actions 全部通過後，**合併前再問 Stanley 一次**。
3. **使用指南** `docs/use-guide.md`，給未來的 Stanley 看，內容包括：
   - 系統是什麼、架構一張圖。
   - 啟動方式：docker compose、本機開發、warroom 三種。
   - 必要的環境變數和 API key：FinMind token、JWT secret、Telegram／st-notify、SEC EDGAR 聯絡信箱、資料庫密碼。
   - 每個功能（每個前端頁面）怎麼用，對應哪些 API。
   - 資料怎麼補：手動同步、從零重灌。
   - 怎麼重新打開排程。
   - 常見問題。
   - 目前的分支狀態。
4. **README 更新**：功能表補齊到現況，加「文件導覽」段，連到 `docs/use-guide.md` 和本設計文件。
5. **清理**
   - 本地分支：刪掉 `git --merged main` 判定已合併的，以及 GitHub 上對應 PR 狀態是 MERGED 的。
   - 遠端分支：只刪 GitHub 上對應 PR 狀態是 MERGED 的。**刪除前把清單給 Stanley 確認。**
   - 截圖：根目錄 72 張 PNG 搬到 repo 外的 `~/stanley-project/archive/uni-seeker-screenshots/2026-12-08/`，不刪除。挑幾張最新的、能代表現況的頁面截圖放到 `docs/images/` 給指南用，`.gitignore` 要加 `!docs/images/*.png`。
6. **停服務**（在開關合併以後做）
   - 用 warroom 停掉 `uni-seeker-backend`、`uni-seeker-frontend`。
   - Stanley 2026-12-08 選了永久停：在 warroom repo（`stanleyoho/warroom`）把 `services.yaml` 這兩段設定註解掉，旁邊寫上停用日期和還原步驟，格式照 bitfinex 那段（`services.yaml:34-38`）。從 warroom 的 main 開一個新分支 commit，走 PR 合併。warroom 本身有一些和這次無關的未提交變更（`.claude/worktrees/*` 被刪、`.env.warroom.pre-cutover`），一律不碰。
   - 改完以後重啟 warroom，確認不會再把這兩個服務拉起來。
   - 用 `launchctl bootout` 卸載 `com.stanley.twse-stock-scanner`，plist 檔保留。
7. **同步到 GitHub**：上面 1～5 的程式碼和文件，包括本設計文件和 `tasks/`，都走 PR 合進 main。

## 4. 不做的範圍

- 不把功能抽成獨立套件（方案 B）。
- 不刪也不備份本地 PostgreSQL 的 `uni_seeker` 資料庫，保持原狀。
- 不重構程式，不加新功能。
- 不改 `2026-finance-unicorn` 的程式，也不刪它的 plist。
- warroom repo 只改 `services.yaml` 裡 uni-seeker 的那兩段，其他不動。
- 根目錄其他已進版控的檔案（`findings.md`、`progress.md`、`task_plan.md`、`GEMINI.md`）不搬也不刪。

**絕對不能發生的情況**
- 照使用指南操作卻跑不起來。
- 刪掉無法還原的東西：沒合併的分支、截圖原檔。
- 排程開關讓手動同步或回測背景工作也一起停掉。

## 5. 方案比較

| 方案 | 內容 | 取捨 | 結果 |
|---|---|---|---|
| A 收起來、能重新跑 | 開關、合併、清理、指南、停服務 | 工作量中等，直接對應「之後照指南用」 | **Stanley 選這個** |
| B 抽成獨立套件 | 指標、回測、FinMind client 抽成可 `pip install` 的套件，再加上 A | 工作量大，目前沒有別的專案要用 | 否決 |
| C 先做 A，B 之後另開 | 同 A | 與 A 相同 | 等同 A |

**排程怎麼關**：Stanley 選「加開關＋停服務」。只停服務的話，以後重新啟動時排程會自動恢復同步。只加開關的話，前後端會繼續佔用資源。

## 6. 順序與依賴

1. 先合併修正分支（目標 2）。它改了同步和通知的程式（`sync_manager`、`notify`），和排程開關可能改到同一批檔案，所以要先合。
2. 從新的 main 開 `chore/archive-and-use-guide` 分支，做開關（目標 1）。開關的程式和指南、README 可以平行做，但指南要寫開關的實際變數名，所以以開關的實作為準。
3. 開關的 PR 合併以後，才停 warroom 服務（目標 6），避免中間空窗期排程又跑起來。
4. 清理分支和截圖（目標 5）和上面的步驟沒有共用檔案，可以平行做。刪遠端分支要等 Stanley 確認清單。

## 7. 驗收

- 開關：單元測試涵蓋 `scheduler_enabled=False` 和 `True` 兩種情況下 lifespan 的行為。後端測試和 typecheck 全部通過。實際啟動後 `GET /api/v1/sync/scheduler` 回傳 `"running":false`。手動 `POST /api/v1/sync/run/{task}` 仍然能跑。
- 指南：從乾淨的 clone（放 scratchpad）照 `docs/use-guide.md` 用 docker compose 啟動。前端首頁能打開，`/api/openapi.json` 回 200。本機 5432 已經被 PostgreSQL 佔用，指南要寫怎麼改用別的 port，驗收時就照指南的寫法做。
- CI：所有 PR 的 pytest 都要通過。ruff、mypy 紅燈可以接受（Stanley 2026-12-08 決定）。
- 清理：刪分支前後的數量和清單都附輸出原文。截圖搬移前後的檔數要一致。
- 停服務：warroom 重啟後，Overview 頁不再出現 uni-seeker 這兩個服務。`lsof -i :8000 -i :3001` 沒有 uvicorn 或 next 的程序。`launchctl list | grep twse-stock-scanner` 沒有結果。`launcher.err` 的行數不再增加。

## 8. 主線補的決定（builder check 後，Stanley 可以推翻）

- **兩組排程都關掉怎麼驗證**：不擴充 `/sync/scheduler` API，因為範圍不做新功能。改用單元測試驗證：開關關閉時，`auto_scheduler.is_running` 和 `app.scheduler.get_scheduler().running` 都是 False；開關打開時兩者都是 True。
- **指南照實際的目錄結構寫**：不改 Dockerfile 和 compose。指南要寫清楚四件事：上層目錄的擺法（`stanley-project/Uni-Seeker` 和 `stanley-project/adaptive-alpha-engine` 並排）、AAE 的 rev `d0078f2`、需要 GitHub SSH key、本機 5432 被佔用時怎麼改 port。驗收時在 scratchpad 照同樣的結構 clone 兩個 repo 來試。
- **刪本地分支的規則**：分支最新 commit 已經在 main 的歷史裡，或等於 GitHub 上 MERGED PR 的 `headRefOid`，才刪。其他分支一律保留，在報告裡列出來。這個規則保證不會丟掉任何沒合併的 commit。
- **刪遠端分支的規則**：同樣以「最新 commit 等於 MERGED PR 的 `headRefOid`」為條件。刪除前把清單給 Stanley 確認。
- **CI 門檻（2026-12-08 Stanley 改）**：main 的 mypy 從 2026-06-22 起就一直失敗。Stanley 決定型別和格式檢查都不修，合併門檻改成 pytest 全過，下面這一條作廢。
- ~~**修正分支的 CI 沒過**~~：失敗原因在這 5 個 commit 裡，就在原分支上修，由 Sonnet 實作、Opus 審查。如果 main 本身也是同樣的失敗（原本就有的問題），先停下來回報 Stanley，不自己跳過任何 workflow。
- **`backend/data/`**：這是執行時產生的資料（Telegram 投遞失敗的佇列），加進 `.gitignore`，不進版控。
- **Docker 模式下的 Telegram**：容器裡讀不到主機的 `~/.config/st-notify/token`。不改 compose，在指南裡註明 docker 模式下 Telegram 通知不會發；要用的話改走本機或 warroom 模式。

## 9. 交給實作者決定的事

- 開關要放在 `main.py` 的 lifespan 判斷，還是放進各個 scheduler 的 `start()` 裡。條件是 `/sync/scheduler` 要回報正確的狀態。
- 指南的章節細節和截圖要挑哪幾張。
- 判斷「PR 已 MERGED」的方式（例如 `gh pr list --state merged --json headRefName`）。
