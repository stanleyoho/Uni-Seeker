# 2026-12-08-archive-and-use-guide：Uni-Seeker 封存整理、排程開關與使用指南

- 建立：2026-12-08
- 狀態：processing
- 專案：/Users/stanley/stanley-project/Uni-Seeker
- 相關：`docs/design/2026-12-08-archive-and-use-guide.md`

## 需求脈絡

- 2026-12-08 Stanley 認為排程收的資料已經沒用，想關掉排程。他要整理專案、把功能整理好並同步到 GitHub、寫一份使用指南，讓日後能照著重新跑起來。使用指南也要同步到 GitHub。
- 2026-12-08 選方案 A（收起來、以後能重新跑），不抽成獨立套件。
- 2026-12-08 決定：
  - 排程用「加開關＋停 warroom 服務」的方式關。
  - 修正分支 `fix/finmind-otc-symbol-and-sync-visibility` 開 PR，CI 過了以後合併，合併前再問一次。
  - 刪本地和遠端已合併的分支，刪遠端前先列清單給 Stanley 確認。
  - 截圖搬出 repo，不刪。
  - launchd 的 `com.stanley.twse-stock-scanner` 卸載，plist 保留。
- 2026-12-08 builder check 之後補了 7 項決定（設計文件 §8）。warroom 的服務設定改成註解掉、永久停用（Stanley 選擇），可以改 warroom repo 裡 `services.yaml` 的那兩段。
- 2026-12-08 T1 的 self-review 發現：main 的 Backend CI 從 2026-06-22 起，mypy 一直失敗（`stock_info.py` 有 2 個錯）；修正分支又新增了 ruff 1 個錯、mypy 9 個錯。Stanley 說「不修，我只要它的功能模組之後可以用」。主線的理解：型別和格式檢查都不修，PR 的合併門檻從「CI 全綠」放寬成「pytest 全過」，ruff 和 mypy 紅燈可以接受。修正分支 5 個 commit 新增的 94 行註解照原樣保留（Stanley 選擇）。
- 2026-12-08 T5 實測 docker 建置失敗（st-notify 是私有 repo，映像建置時拿不到）。Stanley 選「以本機模式為主」：不改程式，指南以本機模式當主要啟動方式，docker 章節寫明目前建置會失敗，附上錯誤原文和修法。
- 不做的範圍：抽成獨立套件、刪除或備份資料庫、重構、新功能、改 2026-finance-unicorn 的程式。

## 計畫

- 計畫：`docs/design/2026-12-08-archive-and-use-guide-plan.md`（計畫表有 T1–T10，分 Batch A–G）。
- Batch A：T1 修正分支 PR 合併 → Batch B（並行）：T2 排程開關、T3 截圖與 .gitignore、T7 本地分支 → Batch C：T4 使用指南與 README → Batch D：T5 實跑驗證 → Batch E：T6 封存 PR、T8 遠端分支 → Batch F：T9 停 warroom 與 launchd → Batch G：T10 收尾。

## 狀態紀錄

- 2026-12-08 todo — 建立。設計文件草稿完成，等 Stanley 核准。
- 2026-12-08 todo — Stanley 核准設計文件。計畫寫完，等 Stanley 確認。
- 2026-12-08 processing — Stanley 核准計畫，開始 T1。

## 驗證清單

- [x] T1：修正分支 PR 的 pytest 全過且已合併（ruff 和 mypy 紅燈可接受，附 `gh pr checks` 輸出）
- [x] T2：`test_scheduler_toggle.py` 7 個測試通過；ruff、mypy、pytest 全部通過（附輸出）；兩個 compose 檔都能通過 `docker compose config`
- [x] T3：封存資料夾有 72 張 PNG，根目錄已沒有 PNG；`backend/data/` 被 ignore；`docs/images` 有進版控
- [x] T4：tech-doc 自審和 Opus 讀者審查都通過
- [x] T5：照指南從乾淨 clone 啟動（本機模式），`openapi.json` 回 200，前端回 200，`sync/scheduler` 回 `running:false`
- [ ] T6：封存 PR 的 pytest 全過且已合併（ruff 和 mypy 紅燈可接受）
- [x] T7：本地分支刪除前後的數量和保留清單
- [x] T8：遠端刪除清單經 Stanley 確認；刪除前後的數量
- [ ] T9：warroom 重啟後不再有 uni-seeker；8000 和 3001 沒有程序在 listen；scanner 已卸載，`launcher.err` 行數不再增加
- [ ] Retro Gate 完成

## 證據

- 現況實查的證據見設計文件 §2。
- T1（2026-12-08）：本機在修正分支上跑 `pytest`，結果 `1889 passed, 1 skipped in 835.26s`，覆蓋率 80.91%。`ruff` 有 1 個錯；`mypy` 有 11 個錯，其中 2 個 main 原本就有（`stock_info.py`），9 個是這個分支帶進來的。main 最近一次 Backend CI 是 run 27936599667，失敗在「Type check (mypy)」。PR：https://github.com/stanleyoho/Uni-Seeker/pull/132。CI 的 5 個 check 都在安裝階段失敗，測試沒有跑到：其中 4 個是 `st-notify` 現在是私有 repo（`gh repo view` 回 `PRIVATE`），CI 拿不到；e2e 是 `Playwright does not support chromium on ubuntu26.04-x64`。branch policy 擋下合併，Stanley 同意後用 `--admin` squash 合併，merge commit 是 `ba88900`。
- T3 commit：`8750bc6`（`.gitignore` 和 `docs/images` 5 張）
- T3（2026-12-08）：搬移前根目錄有 72 張 PNG；封存到 `~/stanley-project/archive/uni-seeker-screenshots/2026-12-08/`，共 72 張；搬完根目錄剩 0 張。`docs/images/` 放了 5 張：home、institutional、backtest、financials、portfolio。`screenshots/` 資料夾（21 張，未進版控）不在這次範圍，沒有動。
- T7（2026-12-08）：本地分支從 112 個減到 8 個，刪了 104 個。其中 31 個已在 main 的歷史裡，73 個的最新 commit 等於已合併 PR 的 headRefOid。刪除紀錄（含 SHA）存在 `~/stanley-project/archive/uni-seeker-local-branches-deleted-2026-12-08.txt`。保留的 6 個：`chore/coverage-wave4-sync-manager`、`feat/phase1-foundation`、`feat/phase2-screener-notifier`、`feat/talib-financedb-integration`、`pull-115-merge`，這 5 個沒有已合併的 PR；`feat/e2e-2-pg-integration-gate` 的 SHA 和 PR 的 head 不一致。

- T8（2026-12-08，Stanley 確認清單後執行）：`git ls-remote --heads origin` 從 113 個減到 3 個（剩 main、`feat/schema-wire-w3-market-scanner`、`feat/talib-financedb-integration`）。刪掉的 110 個分支，名稱和 SHA 存在 `~/stanley-project/archive/uni-seeker-remote-branches-deleted-2026-12-08.txt`。本地的 `fix/finmind-otc-symbol-and-sync-visibility` 確認 SHA 等於 PR #132 的 headRefOid 後一併刪除。
- T2（2026-12-08）：commit `4530afc`、`a0acf8a`。Opus 審查第 1 輪沒有必修，2 項建議都採用；第 2 輪通過。審查者實際跑出的結果：`7 passed`（test_scheduler_toggle）、`1089 passed`（tests/unit，加 `--no-cov`；只跑 unit 時算不到 repo 的 70% 覆蓋率門檻，所以關掉覆蓋率檢查）、mypy 檢查 `app/main.py app/config.py` 的結果是 `Success: no issues found in 2 source files`、ruff `All checks passed!`。compose 實際渲染：沒設 `SCHEDULER_ENABLED` 時兩個檔都是 `"false"`，設成 true 時兩個都是 `"true"`。已知不準確的既有註解：`backend/app/main.py:63-65`（只講 13F，但下面那行同時管兩組排程），照規則保留原樣，會在 PR 列出。
- T5（2026-12-08，scratchpad 乾淨 clone；Uni-Seeker 在 `a0acf8a`，AAE 在 `d0078f2`）：
  - docker：`docker compose build backend` 的 exit 是 1，錯誤是 `fatal: could not read Username for 'https://github.com': terminal prompts disabled`（抓 st-notify 時失敗）。
  - 本機模式：
    - `uv sync` exit 0。
    - `createdb uni_seeker_verify` 後跑 `uv run python scripts/init_fresh_db.py`，exit 0，輸出 `✅ Bootstrap complete.`，public schema 共 45 張表。
    - uvicorn 跑在 :18000：`/api/openapi.json` 回 200；`/health` 回 200，內容 `{"status":"ok","services":{"database":"ok","redis":"ok",...}}`；`/api/v1/sync/scheduler` 回 200，內容 `{"running":false,"jobs":[]}`；`/api/v1/sync/status` 回 200，每個 dataset 都是 `never_run`。log 裡沒有 scheduler 啟動的訊息。
    - 前端：`npm install` exit 0，`next dev -p 3002` 回 200。用 Playwright 截圖，首頁正常；console 有 2 個錯誤，都是 `/api/v1/watchlist/` 回 401（沒有登入，屬正常）。
  - 驗證完已刪除 `uni_seeker_verify`，並停掉 18000 和 3002 上的程序。
  - 發現指南的缺口：乾淨 clone 沒有 `backend/.env`，但第 5 節直接 `cat .env`。
  - `docs/images/home.png` 換成這次截的目前版本 UI。
- T4（2026-12-08）：
  - `docs/use-guide.md` 共 422 行、13 章；README 改動 +73／-99 行。
  - 第 1 版寫完後，T5 實測 docker 建置失敗，於是改版：本機模式改為主要方式，docker 章節寫明建置失敗。
  - Opus 讀者審查 1 輪：嚴重 4 項、中等 10 項、輕微 5 項，全部修正。主線用 grep 確認 4 項嚴重問題都已修好（新機器準備在 §3.1、token 在 §11、佔位密碼在 §5.1 和 §12；設計文件 commit 時一起加入）。
  - 掃描 email 和 token：README 沒有命中；指南 3 筆命中都是 `git@github.com` 的 clone 位址。
  - 這次跑 `node -v` 等指令實際取得的版本：Node v25.9.0、npm 11.12.1、PostgreSQL 14.18、Redis 8.8.0、uv 0.13.9。
  - 仍標「未驗證」的項目：brew 安裝指令、容器內跑 `init_fresh_db`、warroom 重啟、沒有 FinMind token 時的行為、docker 裡的 token。

## 檢討（Retro Gate：轉 done 前必填）

- 順利的地方（附證據）：
- 造成返工或卡住的地方（附證據）：
- 流程改進提案（每條寫要改哪個檔、怎麼改；需 Stanley 同意）：
- 上次改進的效果（對照 `~/.claude/process-changelog.md` 中「待驗證效果」的項目）：
