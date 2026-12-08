# 2026-12-08-archive-followup：Uni-Seeker 封存後續（Mac 端清理、warroom 收尾、指南更新）

- 建立：2026-12-08
- 狀態：processing
- 專案：/Users/stanley/stanley-project/Uni-Seeker（另動 /Users/stanley/stanley-project/warroom）
- 相關：`tasks/2026-12-08-archive-and-use-guide.md`（前一個任務，done）；warroom PR #2

## 需求脈絡

- 2026-12-08 Stanley：以後不會在這台 Mac 重啟 Uni-Seeker（要改 docker 架構，並放到工作機跑；這台純開發），Mac 上相關的東西都可以刪。
- 成功的定義：Mac 上沒有 Uni-Seeker／warroom 的執行殘留；warroom 與 Uni-Seeker 指南不再寫「放回 Mac warroom」的還原方法；本機與 GitHub 一致。
- 不做：Uni-Seeker 改 docker 架構、部署到工作機（之後另開任務）；刪 warroom repo 本身、`data/state.db`、`.venv`（Windows 部署來源）；`~/.cache/uni-seeker`（屬 2026-finance-unicorn 的 scanner）。

## 計畫

| Batch | 任務 id | 狀態 | 前置依賴 | 預計觸碰（目錄／共用檔） | 獨占資源 | 驗收依賴 | 認領主線 | 卡點 |
|---|---|---|---|---|---|---|---|---|
| A | W1 warroom 本地舊分支 | done | 無 | warroom 本地 refs | 無 | 無 | 主線 | — |
| A | W2 warroom 刪 uni-seeker 註解段 | verify | 無 | warroom `services.yaml` | 無 | 無 | Sonnet | — |
| B | U1 指南第 2、6 章與任務紀錄 | verify | W2（引用 PR 編號） | `docs/use-guide.md`、`tasks/` | 無 | W2 合併 | 主線 | — |
| — | K1 Windows Kuma 刪 2 個監控 | todo | Windows 主機開機 | Kuma UI | 無 | 無 | Stanley | Windows 主機目前 ping 不到 |

審查：W2、U1 送 PR 前，1 個 Opus medium 一次看兩份 diff。

## 狀態紀錄

- 2026-12-08 processing — Stanley 核准計畫，開始 W1、W2。
- 2026-12-08 processing — W1 完成；W2 PR #3 已開；U1 指南通過讀者審查 2 輪，等兩個 PR 合併。

## 驗證清單

- [x] W1：warroom `git branch` 只剩 `main`
- [ ] W2：`services.yaml` 無 uni-seeker、YAML 能解析、服務清單不變、pytest `621 passed`；PR 合併
- [ ] U1：指南無「放回 warroom」的還原說法；tech-doc checklist 自審；PR 合併
- [ ] 本機與 GitHub 一致（兩個 repo 的 main ab=0/0、工作區乾淨）
- [ ] K1：Stanley 在 Kuma 刪除 2 個監控（由 Stanley 回報）
- [ ] Retro Gate 完成

## 證據

- 本任務核准前已做（Stanley 2026-12-08 說「都可以刪除」）：
  - Mac warroom：`launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.stanley.warroom.plist` 成功；之後 `launchctl list` 查不到、`:7777` 無人監聽、pid 5660 已結束。停之前 warroom 管 0 個服務（剩下 4 個都是 `hosts: [windows]`），重啟後 err.log 無 ERROR／WARNING。
  - 刪除：`~/Library/LaunchAgents/com.stanley.warroom.plist`、`com.stanley.warroom.plist.bak`、`com.stanley.uptime-kuma.plist`（Kuma 安裝資料夾 `stanley-project/uptime-kuma` 早已不存在）；warroom `data/uni-seeker-*.log*`、`data/launchd-warroom.err.log`、`out.log`、`.env.warroom.pre-cutover`（10 個檔、60 MB）；`.env.warroom` 的 `KUMA_PUSH_UNI_SEEKER_BACKEND`／`_FRONTEND` 兩行（權限維持 `-rw-------`）。warroom repo 內有 `com.stanley.warroom.plist.template` 可重建。
  - warroom PR #2（https://github.com/stanleyoho/warroom/pull/2，merge `13925f9`）：移除 `20a4227`（2026-05-29）誤提交的 3 個 `.claude/worktrees/agent-*` gitlink（mode 160000），pytest `621 passed, 4 skipped`。
  - Windows Kuma（`.env.warroom` 的 `KUMA_BASE_URL`，埠 3011）：從 Mac `ping` 100% packet loss、curl 逾時；runbook §3.7 的「暫停 Uni-Seeker monitor」查不到做過的紀錄。
- W1 分析：8 個本地分支 `git rev-list --count main..<b>` 都是 0（全在 main 歷史裡），GitHub 上都沒有對應 PR。

- W1：`git branch -d` 刪除 8 個分支，全部成功（`f5dec11`、`df27492`、`c4ea17e`、`9e84cf2`、`f88bd1e`、`8fc9694`、`3376659`、`5b894ed`），沒有任何一個被以「未合併」拒絕。
- W2：Sonnet 實作 `17a8475`，`services.yaml` 只刪 26 行（原 110–135 行）；服務清單前後都是 `['pressplay', 'patreon', 'post-tracker', 'post-hub-ingest']`；`grep -ci uni-seeker` 為 0；pytest `621 passed, 4 skipped, 1 warning`。PR：https://github.com/stanleyoho/warroom/pull/3。
- 審查（Opus medium，1 位同時看 W2 與 U1）：0 必修。建議採用 2 項：指南 Kuma 那句改標未驗證、不在公開 repo 寫內網 IP（指南與任務檔都已拿掉）。建議不在本任務處理：warroom `scripts/kuma_setup.py:21-22`、`.env.warroom.example:26-27` 仍列 uni-seeker，但同一清單也還有已停用的 bitfinex、chronosync、sports-prophet，整份過時，之後另開任務。
- U1 讀者審查（tech-doc，Opus medium）：第 1 輪嚴重 6 項（同步沒成功判準、最短路徑漏 FinMind token、本機沒有停止與重來、驗證留下的東西沒交代、外部影響沒集中、留了待回覆的問題），都是指南原本就有的缺口；修正時新增 §4.6，所以跑第 2 輪：5 項已解決、1 項（docker 驗證留下的東西）未解決，補上 §5 一段後解決。另外刪除自己留在 scratchpad 的驗證 clone（1.0 GB）。

## 檢討（Retro Gate：轉 done 前必填）

- 順利的地方（附證據）：
- 造成返工或卡住的地方（附證據）：
- 流程改進提案（每條寫要改哪個檔、怎麼改；需 Stanley 同意）：
- 上次改進的效果（對照 `~/.claude/process-changelog.md` 中「待驗證效果」的項目）：
