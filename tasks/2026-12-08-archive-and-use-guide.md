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
- 2026-12-08 verify — T1–T9 完成，進入收尾驗證與 Retro Gate。
- 2026-12-08 done — 驗證清單全勾、Retro Gate 完成，收尾 PR 合併。待 Stanley 自己做：在 Uptime Kuma 暫停 `uni-seeker-backend`、`uni-seeker-frontend` 兩個 push 監控（需登入 Kuma）。

## 驗證清單

- [x] T1：修正分支 PR 的 pytest 全過且已合併（ruff 和 mypy 紅燈可接受，附 `gh pr checks` 輸出）
- [x] T2：`test_scheduler_toggle.py` 7 個測試通過；ruff、mypy、pytest 全部通過（附輸出）；兩個 compose 檔都能通過 `docker compose config`
- [x] T3：封存資料夾有 72 張 PNG，根目錄已沒有 PNG；`backend/data/` 被 ignore；`docs/images` 有進版控
- [x] T4：tech-doc 自審和 Opus 讀者審查都通過
- [x] T5：照指南從乾淨 clone 啟動（本機模式），`openapi.json` 回 200，前端回 200，`sync/scheduler` 回 `running:false`
- [x] T6：封存 PR 的 pytest 全過且已合併（ruff 和 mypy 紅燈可接受）
- [x] T7：本地分支刪除前後的數量和保留清單
- [x] T8：遠端刪除清單經 Stanley 確認；刪除前後的數量
- [x] T9：warroom 重啟後不再有 uni-seeker；8000 和 3001 沒有程序在 listen；scanner 已卸載，`launcher.err` 行數不再增加
- [x] Retro Gate 完成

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
  - 仍標「未驗證」的項目：brew 安裝指令、容器內跑 `init_fresh_db`、沒有 FinMind token 時的行為、docker 裡的 token。warroom 重啟在 T9 實跑過（退役方向），指南第 6 章已改；還原方向沒有實跑。
- T6（2026-12-08）：封存分支 5 個 commit（`8750bc6`、`4530afc`、`a0acf8a`、`b82ecb3`、`1440c22`）。本機完整 pytest：`1896 passed, 1 skipped in 263.97s`，覆蓋率 80.98%，exit 0。PR：https://github.com/stanleyoho/Uni-Seeker/pull/133。CI 5 個 check 都失敗在安裝步驟（Backend CI: Install dependencies；E2E: Install Playwright browsers；obs-gate: Install ruff + project deps；Schema Contract Gate: Install backend；Postgres Integration: Install dependencies），原因同 #132。Stanley 同意後 `gh pr merge 133 --squash --admin`，merge commit `7ac8682`；本地分支確認 SHA 等於 PR headRefOid 後刪除。遠端分支 `chore/archive-and-use-guide` 收尾時經 Stanley 同意，確認 SHA `1440c22` 等於 PR headRefOid 後刪除；Uni-Seeker 遠端剩 main 與 2 個保留分支。
- T9（2026-12-08）：
  - warroom PR：https://github.com/stanleyoho/warroom/pull/1（`06c2104` 註解兩個服務＋退役說明，`de7da46` 補 Kuma 還原句），squash 合併為 `440b53c`。遠端與本地 `chore/retire-uni-seeker` 經 Stanley 同意、確認 SHA `de7da46` 等於 PR headRefOid 後刪除，warroom 遠端只剩 main。warroom main 沒有分支保護也沒有 CI，不需 `--admin`。
  - Sonnet 實作；warroom 測試修改前後都是 `621 passed, 4 skipped, 1 warning`；`load_service_entries` 在這台 Mac 從 `['uni-seeker-backend', 'uni-seeker-frontend']` 變成 `[]`。
  - Opus 審查 1 輪，0 必修。1 項建議：`.env.warroom` 仍設 `KUMA_PUSH_UNI_SEEKER_BACKEND`／`_FRONTEND`，warroom 不再推送後 Kuma 這兩個監控會一直 DOWN（推論，未登入 Kuma 查）。處理：退役說明與指南第 6 章都加上「還原後取消暫停 Kuma 監控」；實際暫停要 Stanley 登入 Kuma 做。
  - 重啟：`launchctl kickstart -k gui/$(id -u)/com.stanley.warroom` 前，8000／3001 由 `Python/2207`、`node/2317` 監聽；重啟後 warroom `state = running`、`pid = 5660`，8000／3001 沒有程序監聽，PID 2207、2317 已不存在，`:7777/` 回 200，`/nav` 不含 uni-seeker，`/service/uni-seeker` 回 404。
  - scanner：`launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.stanley.twse-stock-scanner.plist` 成功，`launchctl list` 查不到（卸載前是 `-	1	com.stanley.twse-stock-scanner`），plist 保留。`launcher.err` 卸載時 18826 行、最後修改 12:40:05；12:41:33、12:46:17、12:47:08 再查都還是 18826 行、修改時間不變（卸載前每 60 秒失敗一次）。
- 收尾後追加（2026-12-08，Stanley 要求）：
  - GitHub 機密檢查（Uni-Seeker 是 PUBLIC）：mirror clone 全部 587 個 commit、3291 個 blob（含 134 個 PR ref）。gitleaks `no leaks found`；st-notify token、`backend/.env` 的 JWT／FinMind token／chat ID／DB URL 實際值逐字比對 blob 與 commit 訊息都是 0 筆；Telegram token 格式 0 筆；68 行帶密碼的 DB URL 都是預設值或佔位（`postgres:postgres`、`change_me`、`${POSTGRES_PASSWORD}`）。warroom（PRIVATE）gitleaks 0 筆。備註：公開 repo 有 1039 個 commit 的作者信箱是個人信箱（git 正常行為，未處理）。
  - Stanley 確認後刪除本機資料（沒有備份）：`dropdb uni_seeker`（1093 MB，之前沒有連線）、Redis key `uni:ai-commentary:2330.TW:2026-06-02`、5 個本地分支（`chore/coverage-wave4-sync-manager` 80498b8、`feat/phase1-foundation` 9170b1f、`feat/phase2-screener-notifier` 466c55a、`pull-115-merge` 831cb35、`feat/e2e-2-pg-integration-gate` 19294ab；後者先移除乾淨的 agent worktree `.claude/worktrees/agent-a8cccfd868b497f65`）、`backend/.env`、`backend/prediction_engine.db`、`backend/data/`、13 張 `.review-*.png`。刪除後 `pg_database` 查不到 `uni_seeker`，`uni:*` key 0 個，本地分支剩 `main`、`feat/talib-financedb-integration`。指南第 2 節改寫。
  - 保留的 2 個遠端分支實查後也刪除（Stanley 確認）：T8 說它們「沒有已合併的 PR」是錯的。`feat/schema-wire-w3-market-scanner` 的 W3 commit `c97e0e5` 等於 PR #72 合併時的 head，W4 commit `61f099a` 由 PR #73 合併（新增的 14 行在 main 的 `api-client.ts` 都找得到）；`feat/talib-financedb-integration`（`508068b`）的 PR #114 是關閉的，但 PR #121（CI green redo of #114）已合併，26 個檔案在 main 都有（13 個相同、13 個是 main 後來又改過）。刪除前確認遠端 SHA，刪除後遠端與本機都只剩 `main`。指南第 13 節改寫。

## 檢討（Retro Gate：轉 done 前必填）

- 順利的地方（附證據）：
  - 兩次 Opus 審查都 0 必修：T2 第 1 輪 2 項建議、第 2 輪通過；T9 1 輪 1 項建議。
  - 封存分支完整 pytest 一次過：`1896 passed, 1 skipped`，exit 0。warroom 測試修改前後都是 `621 passed`。
  - T5 從乾淨 clone 實跑，抓到 2 個只看文件看不出來的問題：docker 建置失敗、乾淨 clone 沒有 `backend/.env`。
  - 範圍外修改 0 次：warroom 未提交的 `.claude/worktrees/*` 刪除與 `.env.warroom.pre-cutover` 都沒動（Sonnet 回報＋Opus 審查確認）。
- 造成返工或卡住的地方（附證據）：
  - 主線第 1 次回覆用英文，Stanley 糾正「用中文啊」。
  - T1 主線在 `&&` 串接裡接 `| tail`，exit code 變成 tail 的 0，ruff 1 個錯、mypy 11 個錯第一次沒看到，重查才發現。T9 Sonnet 在 prompt 明寫不准 pipe tail 的情況下，baseline 還是接了 `tail -n 15`（自己回報）。
  - T4 指南第 1 版以 docker 為主要啟動方式，T5 實跑 docker 建置失敗，指南改版成本機模式為主，另補 `backend/.env` 步驟。原因：計畫把寫指南（Batch C）排在實跑驗證（Batch D）之前。
  - 計畫沒想到 Kuma 監控：T9 Opus 審查才提出 `.env.warroom` 的 `KUMA_PUSH_UNI_SEEKER_*`，多 1 個 commit（`de7da46`）與指南第 6 章 1 步。
  - CI 因 st-notify 變私有而全紅（外部因素），#132、#133 都要 Stanley 個別同意 `--admin`。
- 流程改進提案（每條寫要改哪個檔、怎麼改；需 Stanley 同意）：
  - P1：`~/.claude/CLAUDE.md` 模型分工鐵律的「`&&` 串接」那條補一句，範圍改成全域（主線與子 agent 都適用）：`&&` 串接裡不接 `| tail`／`| head`；要截短輸出就 `cmd > log 2>&1; echo rc=$?` 再讀 log。目前這條規則只寫在 collab-run（changelog 2026-12-02、12-07 兩列）。證據：T1 主線、T9 Sonnet 各 1 次。
  - P2：`~/.claude/CLAUDE.md`「Brainstorm → Plan」第 2 步加：使用指南／操作手冊類任務，計畫裡先實跑主要啟動路徑，再寫文件。證據：T4 第 1 版寫完後 T5 發現 docker 建置失敗，指南改版。
  - P3：新增 memory（reference 類）「warroom 服務退役清單」：退役前 grep 服務名稱涵蓋 `services.yaml`、`.env.warroom`（Kuma push）、`scripts/kuma_setup.py`、`scripts/backup_all.sh`，並在 Kuma 暫停監控。證據：T9 Kuma 監控是審查才發現。
- Stanley 勾選結果（2026-12-08）：P1、P2、P3 全採用。P1、P2 已改 `~/.claude/CLAUDE.md`（備份 `CLAUDE.md.bak-2026-12-08-uniseeker`），P3 寫成專案 memory `warroom-service-retirement-checklist`；三條都記進 `~/.claude/process-changelog.md`，效果待驗證。
- 上次改進的效果（對照 `~/.claude/process-changelog.md` 中「待驗證效果」的項目）：
  - 2026-12-03「實作派工 prompt 固定寫 `&&` 串接」：T9 prompt 寫了 `&&`，Sonnet 兩次 commit 都在 pytest 與 YAML 檢查全過後才 commit，0 次「沒過就 commit」＝符合（樣本 1）。已記入 changelog。
  - collab-run 的 rc／tail 規則（12-02、12-07）只適用 collab 主線，本任務不是 collab，不計樣本；但本任務 2 次 tail 吃掉 exit code，是 P1 的依據。
