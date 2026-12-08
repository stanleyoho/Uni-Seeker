# Uni-Seeker 使用指南

讀者：半年後想把已封存的 Uni-Seeker 重新跑起來的 Stanley。讀完要能：啟動後端與前端、灌入資料、打開排程、知道哪些功能要什麼資料、知道哪裡有已知問題。

本文件寫於 2026-12-08。文中「驗證」指當天在這台 Mac 上實際跑過的指令；沒驗證的標「未驗證」。為什麼封存、決策過程見 `docs/design/2026-12-08-archive-and-use-guide.md`。

## 1. 這是什麼

台股（含部分美股）分析平台：行情與技術指標、篩選器、低基期排行、財報與估值、策略回測、三大法人、13F 機構持股、持股與交易日誌、通知。

```
瀏覽器 ──> frontend (Next.js 16, :3000／3001／3002)
              │  fetch NEXT_PUBLIC_API_URL
              v
          backend (FastAPI, :8000, /api/v1/*) ──> PostgreSQL 16 (:5432)
              │                                 └─> Redis 7 (:6379)
              ├─ 排程（預設關閉，見第 10 節）──> FinMind / TWSE / TPEX / SEC EDGAR
              └─ 通知 ──> st-notify ──> Telegram（第 11 節）
```

來源：`docker-compose.yml`（服務與連接埠）、`frontend/package.json`（`"next": "16.2.4"`）、`backend/app/api/v1/router.py`（路由）。

## 2. 目前狀態（2026-12-08）

- 專案已封存。所有程式都已合併進 `main`（2026-12-08 封存 PR 是 #133）。
- **資料同步與背景排程預設關閉**：`UNI_SCHEDULER_ENABLED` 預設 `False`（`backend/app/config.py` 的 `scheduler_enabled`；docker 模式的變數名是 `SCHEDULER_ENABLED`，見第 10 節）。不設定就不會自動抓資料、不會發 Telegram。要開見第 10 節。
- **不再由 warroom 執行，也不在這台 Mac 長期跑**：warroom 的 Uni-Seeker 設定已刪除，這台 Mac 的 warroom 也已停用（見第 6 節）。之後要長期跑，方向是改成 docker 架構、部署到另一台長期開機的工作主機（哪一台未定）；這項工作還沒做，目前 docker 建置的問題見第 5 節。
- **本機資料已刪除（2026-12-08，沒有備份）**：PostgreSQL `uni_seeker`（約 1.1 GB）、Redis 的 `uni:*` key、`backend/.env`、`backend/prediction_engine.db`、`backend/data/`。重啟要照下面的最短重啟路徑建空資料庫、重建 `backend/.env`（FinMind token 回 finmindtrade.com 帳號重拿），再依第 9 節手動同步資料。
- 截圖已搬離專案根目錄：`~/stanley-project/archive/uni-seeker-screenshots/2026-12-08/`。已刪除的遠端分支記錄在 `~/stanley-project/archive/uni-seeker-remote-branches-deleted-2026-12-08.txt` 與 `uni-seeker-local-branches-deleted-2026-12-08.txt`。

- **會動到外部的動作**（其他步驟只影響本機）：
  - 手動同步（第 9 節）會呼叫 FinMind 等外部 API、消耗 FinMind 額度；`run-all` 開始與結束時各發一則 Telegram。
  - 打開排程（第 10 節）後，後端會定時抓資料並發 Telegram。
  - 停掉或改連接埠前，先確認 8000、3000–3002 沒有被其他專案占用。

### 最短重啟路徑

照順序做，每步的細節在連結的章節：

1. clone 專案、備好工具與 GitHub 存取（第 3.1 節）
2. 建 `backend/.env`，要同步資料就一併填 FinMind token（第 4.2 節）
3. `uv sync`（第 4.1 節）
4. `createdb` 並跑 `init_fresh_db.py`（第 4.3 節）
5. 啟動後端（第 4.4 節）
6. 啟動前端（第 4.5 節）
7. 手動同步資料：先 `stock_info`，再 `prices`；`GET /api/v1/sync/status` 裡該任務的 `status` 變成 `completed` 才算成功（其他值的意思見第 9 節）
8. 查 `GET /api/v1/health/data`：`prices` 的判定是 `ok` 就能用；排程關著時 `overall` 不會是 `ok`（原因見第 9 節）
9. 要自動更新或通知再開排程與通知（第 10、11 節）

## 3. 前置需求

### 3.1 新機器準備

本文件的路徑都假設專案在 `/Users/stanley/stanley-project/`；clone 到別處就自行替換。

```bash
mkdir -p /Users/stanley/stanley-project && cd /Users/stanley/stanley-project
git clone git@github.com:stanleyoho/Uni-Seeker.git
git clone git@github.com:stanleyoho/adaptive-alpha-engine.git   # 只有 docker 模式需要；本機模式由 uv 經 ssh 取得
brew install uv postgresql@16 redis node                        # 未驗證：2026-12-08 沒有執行
brew services start postgresql@16 && brew services start redis  # 未驗證：同上
gh auth login && gh auth setup-git                              # st-notify 走 https，需要憑證
```

- GitHub 存取要同時滿足：ssh key（AAE＝`adaptive-alpha-engine`，私有套件 repo，網址 `ssh://git@github.com/...`）與 https 憑證（st-notify）。
- 2026-12-08 在這台 Mac 實測用的版本（「tested with」，不是下限）：Node v25.9.0、npm 11.12.1、PostgreSQL 14.18（Homebrew）、Redis 8.8.0、uv 0.13.9。上面 brew 的 `postgresql@16` 是 README 與 compose 寫的版本，沒有在本機模式驗證過；這台實測是 14.18。
- Telegram token 檔見第 11 節。

### 3.2 相依項目

| 項目 | 要求 | 來源 |
|---|---|---|
| 兩個 repo 並排 | `Uni-Seeker/` 與 `adaptive-alpha-engine/` 放在同一個父目錄下。docker build 一定要這樣；本機模式的 `uv sync` 是用 git 抓 AAE，不依賴並排 | `docker-compose.yml` 的 `context: ..`；`backend/Dockerfile` 的 `COPY adaptive-alpha-engine/packages/...` |
| adaptive-alpha-engine 版本 | 本機模式用 `pyproject.toml` 釘住的 rev `d0078f2`（ssh 取得）。docker 模式不看 rev，直接複製兄弟資料夾目前 checkout 的內容（驗證 2026-12-08：兄弟資料夾在 `main`，HEAD `407df28`，不是 `d0078f2`） | `backend/pyproject.toml:55-56`、`backend/Dockerfile:38-39` |
| st-notify | rev `6c6311e8dddc4fb5eec99105c7a9c7b29f6e7c40`，**現在是私有 repo**（驗證 2026-12-08：`gh repo view` 查 st-notify 的 `isPrivate` 回傳 `true`）。`backend/pyproject.toml:59` 的註解寫「PUBLIC」已過時，沒有修改 | 設定在 `backend/pyproject.toml:60`；過時註解在 `:59` |
| GitHub 存取 | 本機要能取得上述兩個私有 repo：ssh key（AAE）、https 憑證（st-notify，例如 `gh auth setup-git`）。2026-12-08 乾淨 clone 驗證：主機既有的 git 憑證可同時抓到兩者 | 同上 |
| uv | 管理 `backend/.venv`；驗證版本 `uv 0.13.9`；repo 有 `backend/uv.lock` | `backend/pyproject.toml` |
| Python | `>=3.12`（uv 會處理） | `backend/pyproject.toml:5` |
| PostgreSQL、Redis | 本機模式要自己有。tested with PostgreSQL 14.18、Redis 8.8.0（驗證 2026-12-08：`lsof` 看到 postgres 在 5432、redis-server 在 6379）；docker 用 `postgres:16-alpine`、`redis:7-alpine` | `docker-compose.yml` |
| Node | 前端 `npm install`／`npm run dev`。tested with Node v25.9.0、npm 11.12.1；docker 的前端 image 用 `node:20-alpine`。最低版本需求：未驗證 | `frontend/Dockerfile` |
| Docker | 只有走第 5 節才需要；Docker Compose v2（驗證用 `Docker Compose version 5.5.0`） | `docker compose version` |

## 4. 啟動方式 A：本機開發（主要方式）

2026-12-08 在乾淨 clone 上完整驗證過（`uv sync`、建 DB、後端、前端都通過，細節在各小節）。docker 目前 build 不起來，所以這是支援的啟動方式。

### 4.1 安裝後端依賴

```bash
cd /Users/stanley/stanley-project/Uni-Seeker/backend
uv sync
```

驗證：exit 0，`.venv` 建好；AAE 經 ssh、st-notify 經 https，都由主機既有 git 憑證取得。第一次裝需要網路與 GitHub 權限（第 3.1 節）。

### 4.2 建立 `backend/.env`

乾淨 clone 沒有這個檔（被 `.gitignore` 排除），**要自己建**。後端從啟動時的工作目錄讀 `.env`（`backend/app/config.py`：`env_file=".env"`），所以要在 `backend/` 底下啟動。最少三行（驗證可啟動）：

```bash
UNI_DATABASE_URL=postgresql+asyncpg://<mac 使用者名>@localhost:5432/uni_seeker
UNI_REDIS_URL=redis://localhost:6379/0
UNI_JWT_SECRET_KEY=<用 openssl rand -hex 32 產生>
```

要同步資料（第 9 節）再加一行 `UNI_FINMIND_API_TOKEN=<token>`，token 在 finmindtrade.com 帳號取得。其他變數見第 7 節。不要設 `UNI_SCHEDULER_ENABLED`，排程預設關閉（第 10 節）。

### 4.3 建資料庫並建表

```bash
createdb uni_seeker
cd /Users/stanley/stanley-project/Uni-Seeker/backend
uv run python scripts/init_fresh_db.py
```

驗證（2026-12-08，新的空 DB）：exit 0，輸出最後一行 `✅ Bootstrap complete.`，public schema 有 45 張表。這支腳本用 `Base.metadata.create_all` 建表再 `alembic stamp head`；單純 `alembic upgrade head` 在空 DB 會失敗（腳本開頭 docstring 說明）。腳本拒絕在已有資料的 DB 上執行，要覆蓋需 `--force`。2026-12-08 驗證時用的是另一個暫時資料庫與暫存目錄裡的乾淨 clone，驗證完都已刪除（`dropdb`、刪暫存目錄），埠 18000、3002 上的程序也已停掉。

### 4.4 啟動後端

```bash
cd /Users/stanley/stanley-project/Uni-Seeker/backend
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

驗證（2026-12-08，用埠 18000，因為當時 warroom 還占著 8000）：

| 請求 | 結果 |
|---|---|
| `GET /api/openapi.json` | 200 |
| `GET /health` | 200，`{"status":"ok","services":{"database":"ok","redis":"ok",...}}` |
| `GET /api/v1/sync/scheduler` | 200，`{"running":false,"jobs":[]}`（排程關閉的預期結果） |
| `GET /api/v1/sync/status` | 200，每個資料集都是 `never_run`（空 DB 的預期結果） |

### 4.5 啟動前端

```bash
cd /Users/stanley/stanley-project/Uni-Seeker/frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1 npm run dev -- -p 3001
```

- 前端預設連 `http://localhost:8000/api/v1`（`frontend/src/lib/api-client.ts:5`）；後端不在 8000 就要設 `NEXT_PUBLIC_API_URL`。
- 前端埠只能在 3000、3001、3002 擇一，後端 CORS 白名單是這三個埠各配 `localhost` 與 `127.0.0.1`，共 6 個來源（`backend/app/main.py:103-110`）。用其他埠要設 `UNI_CORS_EXTRA_ORIGINS`（第 7 節）。
- 驗證（2026-12-08，後端 18000、前端 3002）：`npm install` exit 0；`/` 回 200 且頁面可顯示。空 DB 時大盤指標仍會顯示（它們從外部來源載入），三大法人、訊號頁顯示「尚無資料」。
- 瀏覽器 console 會出現 `GET /api/v1/watchlist/` 401，是還沒登入的預期結果，不是故障。
- 前端剛開時多數頁面沒有資料，接著做第 9 節。

### 4.6 停止與重來

1. 停服務：在跑後端、前端的兩個終端機各按 Ctrl-C。
2. 確認排程沒開：`backend/.env` 裡沒有 `UNI_SCHEDULER_ENABLED=true`（第 10 節）。
3. 要清空資料重來：

```bash
dropdb uni_seeker                      # 刪掉整個資料庫，無法復原
createdb uni_seeker
cd /Users/stanley/stanley-project/Uni-Seeker/backend
uv run python scripts/init_fresh_db.py
```

已有資料的資料庫不想刪，可以改跑 `init_fresh_db.py --force` 覆蓋（第 4.3 節）。第 3 步未在 2026-12-08 實跑（實跑的是空資料庫的 `createdb` 加 `init_fresh_db.py`）。

## 5. 啟動方式 B：docker compose（目前 build 失敗）

**2026-12-08 驗證：`docker compose build backend` exit 1。**

```
error: Failed to download and build `st-notify @ git+https://github.com/stanleyoho/st-notify.git@6c6311e8dddc4fb5eec99105c7a9c7b29f6e7c40`
fatal: could not read Username for 'https://github.com': terminal prompts disabled
```

原因：`backend/Dockerfile` 只把 AAE 兩個套件改成 COPY 進 image 的本機 path，st-notify 仍在 image 內用 `git+https` 從 github.com 抓；st-notify 現在是私有 repo，image 內沒有憑證（`backend/Dockerfile:38-39, 52-62`）。決議：不改程式與 Dockerfile，主要方式改走第 4 節。

這次驗證留下的東西：建置在抓 st-notify 時就失敗，沒有產生 Uni-Seeker 的 image，也沒有 container 或 volume（2026-12-08 `docker image ls`、`docker ps -a`、`docker volume ls` 都查不到 uni-seeker）。第 5.2 節用到的 `docker-compose.override.yml` 寫在暫存目錄的乾淨 clone 裡，已隨 clone 刪除。失敗前已完成的建置步驟留在 Docker 的共用建置快取，和其他專案的快取混在一起，沒有個別清；要清可跑 `docker builder prune`，但它會一併清掉所有專案沒在用的快取。

要讓 docker 能用，需要擇一修（尚未選擇、尚未實作）：

- 把 st-notify 改回公開 repo。
- 在 `backend/Dockerfile` 比照 AAE，把兄弟資料夾的 st-notify checkout COPY 進 image 並改成 path 來源。
- 用 docker build secret 把 GitHub 憑證傳進 build。

以下內容只有在 build 修好之後才有用。連接埠與 `.env` 的部分已驗證 compose 設定能合併；容器實際起得來未驗證。

### 5.1 建立 `.env`

```bash
cd /Users/stanley/stanley-project/Uni-Seeker
cp .env.example .env
```

`.env.example` 已經帶有 `POSTGRES_PASSWORD`、`JWT_SECRET_KEY` 的非空佔位值，所以 `cp` 之後 compose 不會報錯，而是**用佔位密碼啟動**。**這兩個一定要改掉**：

- `POSTGRES_PASSWORD`：任意字串。
- `JWT_SECRET_KEY`：任意長隨機字串，例如 `openssl rand -hex 32`。

只有 `.env` 不存在、或這兩行被刪掉時，compose 才會報錯（`docker-compose.yml` 用 `${POSTGRES_PASSWORD:?...}`、`${JWT_SECRET_KEY:?...}`）。

compose 的 `environment:` 會直接組出 `UNI_DATABASE_URL`、`UNI_REDIS_URL`，所以根目錄 `.env` 裡同名的 `UNI_` 值不會用到。排程開關在 docker 模式叫 `SCHEDULER_ENABLED`（第 10 節）。完整變數見第 7 節。

### 5.2 連接埠被占用時

`docker-compose.yml` 把 5432、6379、8000、3000 綁在主機上。這台 Mac 已有本機 PostgreSQL（5432）、Redis（6379），8000 也常被占用（驗證 2026-12-08：`lsof -iTCP:5432 -iTCP:6379 -iTCP:8000 -sTCP:LISTEN` 看到 postgres、redis-server、Python 在聽）。兩種處理：

**做法一：停掉本機服務。** 停 PostgreSQL、Redis 與占用 8000 的程式後直接 `docker compose up`。簡單，但會影響其他專案。

**做法二：本機 override 檔（建議）。** 在專案根目錄建立 `docker-compose.override.yml`，compose 會自動讀取。這個檔名已列在 `.gitignore`。

```yaml
services:
  db:
    ports: !override
      - "15432:5432"
  redis:
    ports: !override
      - "16379:6379"
  backend:
    ports: !override
      - "18000:8000"
  frontend:
    ports: !override
      - "3001:3000"
```

- 必須用 `!override`。不用的話 `ports` 是「附加」不是「取代」，原本的 5432 仍會被綁（驗證 2026-12-08：不加 `!override` 時 `docker compose config` 的 db 同時出現 `published: "5432"` 與 `"15432"`）。
- 前端選 3001 而不是別的埠：後端 CORS 白名單只有 3000、3001、3002（各含 `localhost` 與 `127.0.0.1`）。用其他埠要設 `UNI_CORS_EXTRA_ORIGINS`。compose 的 `environment:` 沒有傳這個變數；容器是否會從 bind-mount 進去的 `backend/.env` 讀到它，是推論（見第 7 節開頭），未在容器內驗證，所以直接用 3001 最保險。
- 後端改到 18000 後，要把 `.env` 裡既有的 `API_URL=http://localhost:8000/api/v1` **改成** `http://localhost:18000/api/v1`，前端才連得到。

驗證（2026-12-08，不啟動容器，只檢查合併後設定）：

```
$ API_URL=http://localhost:18000/api/v1 docker compose --env-file .env.example \
    -f docker-compose.yml -f docker-compose.override.yml config | grep -E "published|NEXT_PUBLIC_API_URL"
        published: "18000"
        published: "15432"
      NEXT_PUBLIC_API_URL: http://localhost:18000/api/v1
        published: "3001"
        published: "16379"
```

### 5.3 啟動與建表

```bash
docker compose up -d --build
docker compose exec backend python scripts/init_fresh_db.py
```

compose 與容器啟動都不會建表（`backend/Dockerfile` 的 CMD 只跑 uvicorn），所以要手動跑第二行。容器內執行結果：未驗證（本機模式的同一支腳本已驗證，見第 4.3 節）。

### 5.4 確認與停止

- 後端：`http://localhost:18000/docs`（沒用 override 則 `:8000`）。
- 前端：`http://localhost:3001`（沒用 override 則 `:3000`）。
- 停止：`docker compose down`（資料在 volume `pgdata`，`down -v` 才會清掉）。

## 6. warroom（已不再執行 Uni-Seeker）

warroom 是本機的服務監控面板。2026-12-08 之前它負責跑 Uni-Seeker 的後端（`uvicorn :8000`）與前端（`npm run dev -- -p 3001`）；現在已不再管理 Uni-Seeker，這條啟動方式也不再提供。

| 日期 | 變更 | 位置 |
|---|---|---|
| 2026-12-08 | `services.yaml` 的 `uni-seeker-backend`、`uni-seeker-frontend` 先註解掉 | warroom PR #1（https://github.com/stanleyoho/warroom/pull/1） |
| 2026-12-08 | 註解掉的兩段與退役說明整段刪除 | warroom PR #3（https://github.com/stanleyoho/warroom/pull/3） |
| 2026-12-08 | 這台 Mac 的 warroom 停用：`launchctl bootout` 後刪除 `~/Library/LaunchAgents/com.stanley.warroom.plist`；`.env.warroom` 刪掉 `KUMA_PUSH_UNI_SEEKER_BACKEND`、`_FRONTEND` | 本機（不在版控） |

- 當時的設定原文在 warroom 的 git 歷史：`git -C /Users/stanley/stanley-project/warroom log -p -- services.yaml`。
- Windows 主機上的 Uptime Kuma（埠 3011）原本有 `uni-seeker-backend`、`uni-seeker-frontend` 兩個 push 監控。現在是否還在、是否已暫停：未驗證（2026-12-08 從這台 Mac 連不到該主機）。還在的話會因收不到心跳一直顯示 DOWN，在 Kuma 的網頁介面刪除即可，與 Uni-Seeker 本身無關。

## 7. 環境變數與 API key

後端設定都在 `backend/app/config.py`，環境變數前綴 `UNI_`，並讀工作目錄下的 `.env`（`env_file=".env"`）。docker 模式下，compose 的 `environment:` 傳進去的變數優先。compose 又把 `./backend` bind-mount 進容器的工作目錄（`docker-compose.yml` 的 backend volumes），所以容器很可能也讀得到主機上的 `backend/.env`，其中 `environment:` 沒覆蓋的 `UNI_*` 會從那裡來。這是推論，未在容器內驗證（docker build 目前壞，見第 5 節）。

| 變數（`.env`／環境） | 用途 | 哪裡拿 | 必填？ |
|---|---|---|---|
| `POSTGRES_PASSWORD` | docker 的 DB 密碼 | 自己設 | docker 必填（沒設 compose 報錯） |
| `JWT_SECRET_KEY` | docker 模式的 JWT 簽章（compose 轉成 `UNI_JWT_SECRET_KEY`） | 自己產生 | docker 必填 |
| `POSTGRES_USER`、`POSTGRES_DB` | DB 帳號、庫名 | 預設 `postgres`、`uni_seeker`（compose） | 選填 |
| `UNI_DATABASE_URL`、`UNI_REDIS_URL` | 本機模式的連線字串 | 本機 `backend/.env` | 本機必填 |
| `UNI_JWT_SECRET_KEY` | 本機模式的 JWT 簽章 | 自己產生 | 本機必填（預設空字串） |
| `SCHEDULER_ENABLED`（docker，寫在根目錄 `.env`） | 排程總開關，預設 false；compose 轉成容器的 `UNI_SCHEDULER_ENABLED` | 第 10 節 | 選填 |
| `UNI_SCHEDULER_ENABLED`（本機，寫在 `backend/.env`） | 同上開關；**docker 模式寫這個無效** | 第 10 節 | 選填 |
| `FINMIND_API_TOKEN`／`UNI_FINMIND_API_TOKEN` | FinMind 資料來源（台股主要資料） | finmindtrade.com 註冊取得 | 要同步資料時必填；無 token 能否抓、額度多少：未驗證 |
| `UNI_FINMIND_API_URL` | FinMind API 位址，預設 `https://api.finmindtrade.com/api/v4` | — | 選填 |
| `TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID`（compose） | 舊的 Telegram 設定，**現在不被讀取**（`config.py` 註解：由 st-notify 管理，只為了 .env 驗證保留） | — | 不需要 |
| `~/.config/st-notify/token`（檔案，在主機上） | Telegram bot token，通知實際使用的來源 | Telegram BotFather 的 bot token；新機器要自己建檔，見第 11 節 | 要通知時必填 |
| `API_URL`（compose）／`NEXT_PUBLIC_API_URL` | 前端連後端的位址 | 依你的後端埠 | docker 改埠時必填 |
| `UNI_CORS_EXTRA_ORIGINS` | 額外允許的 CORS 來源（逗號分隔） | — | 選填 |
| `UNI_ENABLE_MONETIZATION` | false 時所有使用者視為 PRO | — | 選填，預設 false |
| `UNI_STRIPE_*` | 付費（Stripe） | Stripe 後台 | 選填，預設空 |
| `UNI_OPENFIGI_API_KEY` | 13F 的 CUSIP 轉代號 | openfigi.com | 選填 |
| `UNI_SEC_EDGAR_USER_AGENT` | 抓 SEC EDGAR 的 User-Agent，須含真實 email | 自己設 | 選填（有預設值） |
| `UNI_SMTP_*` | Email 通知 | 你的 SMTP 服務 | 選填，空值時 email 功能不作用 |
| `UNI_PREDICTION_DB` | prediction_engine 的 SQLite 路徑 | — | 選填，預設 `backend/prediction_engine.db` |
| `UNI_AUTH_RATE_LIMIT_MAX` | 登入限流，0 為關閉 | — | 選填 |

來源：`backend/app/config.py`、`docker-compose.yml`、`.env.example`。

## 8. 功能導覽

前端頁面在 `frontend/src/app/*`；API 前綴在 `backend/app/api/v1/router.py`。下表的「API」欄是從 `frontend/src/lib/api-client.ts` 與各頁引用的 `frontend/src/hooks/use-*.ts` 讀出來的前綴，沒有逐頁追到每個元件，所以細節可能略有出入（該欄整體：未驗證到元件層級）。「資料集」欄是推測該功能讀的同步任務（任務名見第 9 節），是依功能名稱與 `backend/app/modules/sync_manager/tasks/` 的檔名對應，未逐一驗證。

| 頁面（路徑） | 做什麼 | 主要 API 前綴 | 需要的資料 |
|---|---|---|---|
| 首頁 `/`（`app/page.tsx`） | 大盤指數、熱門產業 | `/market`、`/heatmap` | prices |
| 熱力圖 `/heatmap` | 產業漲跌熱力圖 | `/heatmap` | prices、stock_info |
| 個股 `/stocks/[symbol]` | K 線、技術指標、公司資料、融資融券、月營收、估值、AI 評論、加入自選 | `/prices`、`/indicators`、`/company`、`/margin`、`/revenue`、`/valuation`、`/stocks/{symbol}/ai-commentary` | prices、margin、revenue、valuation |
| 個股財報 `/stocks/[symbol]/financials` | 財報、比率、健康評分 | `/financials`、`/financial-metrics` | financials |
| 研究 `/research` | 條件篩選器（含 DSL）與掃描；`/scanner`、`/research/scanner` 永久轉址到這裡，`/research/compare` 轉到 `/research?tab=compare` | `/screener`、`/scanner`、`/signals` | prices；四大買賣點需 signal_scans（由排程 `best_four_point_scan` 產生） |
| 低基期 `/research/low-base` | 以產業估值找低基期個股 | `/low-base` | per_pbr、industry_aggregates |
| ETF 折溢價 `/research/etf-arbitrage` | ETF 預估淨值與折溢價清單 | `/etf-arbitrage` | stock_info、ETF 淨值（只由排程 `etf_nav_sync` 產生，不在 `_tasks` 內，沒有手動同步任務；要有資料得開排程，第 10 節） |
| 三大法人 `/institutional/daily-flows` | 依股票代號查三大法人每日買賣超 | `/tw-institutional` | tw_institutional |
| 13F 持股 `/institutional` | 美國機構 13F 持股、申報人瀏覽 | `/institutional` | f13_filings（SEC EDGAR） |
| 自選與持股摘要 `/portfolio` | 自選股清單、CSV 匯入匯出 | `/watchlist`、`/holdings` | prices |
| 策略回測 `/portfolio/backtest`、`/portfolio/backtest/history` | 單檔策略回測與歷史（背景工作） | `/strategies`、`/backtest` | prices |
| 組合回測 `/portfolio/test` | 投資組合回測 | `/portfolio` | prices |
| 自選股 `/portfolio/watchlist` | 自選股完整管理 | `/watchlist` | prices |
| 持股 `/holdings` | 帳戶、交易、股利、再平衡 | `/holdings` | prices |
| 交易日誌 `/journal`（含 `groups`、`accounts`） | 交易帳戶、分組、逐筆交易、日誌提醒 | `/journal` | 使用者自己輸入 |
| 通知 `/alerts` | 站內通知列表 | `/notifications`、`/me/notifications` | — |
| 設定 `/settings/alerts`、`/settings/notifications`、`/settings/audit` | 警示規則、通知偏好、稽核紀錄 | `/holdings/alerts`、`/me/notifications`、`/institutional`、`/me/audit-logs` | — |
| 登入 `/login` | 註冊／登入（JWT） | `/auth` | — |

另外 `router.py` 還註冊了前端沒有獨立頁面或這次沒追蹤到的 API：`/alpha`、`/factors`、`/predictions`、`/macro`（巴菲特指標、市場溫度）、`/billing`、`/onboarding`、`/me/audit-logs`、`ws`（WebSocket）。

截圖：

- 首頁：`docs/images/home.png`（2026-12-08 的現況 UI）
- 舊版 UI，與現況可能不同：三大法人 `docs/images/institutional.png`、回測 `docs/images/backtest.png`、財報 `docs/images/financials.png`、自選股 `docs/images/portfolio.png`

既有的頁面與 API 對照 `docs/api_page_mapping.md` 最後更新於 2026-05-26，已有與現況不符處（例如它寫 `/api/v1/ranking/low-base`，現在前綴是 `/low-base`），以本節與原始碼為準。

## 9. 資料：手動同步與健康度

排程關閉時，資料只能手動抓。所有 endpoint 在 `backend/app/api/v1/sync.py`，前綴 `/api/v1/sync`。

可用任務名（`backend/app/modules/sync_manager/scheduler.py:84-95` 的 `_tasks`，共 10 項）：`stock_info`、`prices`、`margin`、`tw_institutional`、`per_pbr`、`revenue`、`financials`、`valuation`、`industry_aggregates`、`f13_filings`。

```bash
BASE=http://localhost:8000/api/v1     # 依你的埠調整

curl -X POST "$BASE/sync/run/stock_info"           # 單一任務，可加 ?batch_size=50
curl -X POST "$BASE/sync/run-all"                  # 依序全跑 10 項，同步執行，全部做完才回應（見下）
curl "$BASE/sync/status"                           # 每個資料集上次同步的日期、筆數、錯誤
curl "$BASE/sync/rate-limit"                       # 速率限制剩餘額度（上限寫死 550）
curl "$BASE/sync/scheduler"                        # 排程狀態
```

`run-all` 的順序是 `scheduler.py:60-75` 的 `_TASK_ORDER`：stock_info、prices、margin、tw_institutional、per_pbr、revenue、financials、valuation、industry_aggregates、f13_filings。某一項撞到速率限制時，程式註解寫「繼續跑下一項」（`scheduler.py:223`；`run_all` 在 `:202`），不會中止整串。`sync.py` 裡 `run-all` 與 `run/{task}` 的 docstring 只列舊的四項，已過時。`run-all` 在開始與結束時都發 Telegram（`run_all_with_notify`）。

**`run-all` 是同步的**：endpoint 會 await 全部任務跑完才回傳（`sync.py:84-95`），受速率限制的全市場同步可能跑很久。建議改成一次跑一個任務（`run/{task}`），另開視窗用 `GET /sync/status` 看進度。`run-all` 會不會被 client 或 proxy 逾時切斷：推論，未實測。

**從零灌資料的建議順序**（推論，依據：其他任務要先有股票清單；未實測）：

1. 建表（第 4.3 節）。
2. `stock_info`（股票清單）。
3. `prices`。其餘依需要：`margin`、`tw_institutional`、`per_pbr`、`revenue`、`financials`、`valuation`、`industry_aggregates`。
4. 每步用 `GET /sync/status` 看 `status`、`error_message`。`status` 的值：`never_run`（沒跑過）、`running`、`completed`（完成）、`partial`（撞到速率限制，停在一半）、`error`（`scheduler.py:141`、`:192-198`、`:367`）。遇速率限制（`stopped_reason: rate_limit`）等額度恢復再重跑，同步有進度記錄會接續。「接續」是依 `catchup_sync` 的設計推論，未實測。

`f13_filings` 任務在 `sync_manager/tasks/f13_filings.py`，可以手動跑；排程開啟後另有第 10 節的 13F 排程。

**資料集健康度**：`GET /api/v1/health/data`（`backend/app/api/v1/data_health.py`，不需登入）。回傳每個資料集的筆數、日期、涵蓋率與判定 `ok`／`degraded`／`stale`／`empty`，`overall` 是最差的一項。目前涵蓋 `prices`、`margin`、`signal_scans`、`price_estimates` 四個資料集（`backend/app/modules/data_health/service.py` 的 `_Source` 清單）。重新啟用後先看這支，判斷畫面上的資料能不能信。`signal_scans` 只由排程每天 17:40 的四大買賣點掃描寫入（`backend/app/modules/sync_manager/auto_scheduler.py:97-107`），排程關著時會一直是 `empty`，所以 `overall` 不會是 `ok`；這只影響訊號相關頁面。`price_estimates` 由哪個任務寫入：未查。

## 10. 重新打開排程

開關名稱依啟動方式不同，**設錯名稱不會生效**：

| 啟動方式 | 在哪裡設 | 變數名稱 |
|---|---|---|
| docker compose | 專案根目錄 `.env` | `SCHEDULER_ENABLED=true` |
| 本機開發（uvicorn 跑在 `backend/`） | `backend/.env` | `UNI_SCHEDULER_ENABLED=true` |

docker 模式下 compose 的 `environment:` 把 `${SCHEDULER_ENABLED:-false}` 轉成容器內的 `UNI_SCHEDULER_ENABLED`（`docker-compose.yml`），且 `environment:` 優先於 `backend/.env`，所以在根目錄 `.env` 寫 `UNI_SCHEDULER_ENABLED=true` 對 docker 無效（`.env.example` 兩個名稱都有：`UNI_SCHEDULER_ENABLED=false` 與 `SCHEDULER_ENABLED=false`，docker 只有後者有作用）。改完重啟後端（docker：`docker compose up -d`）。

開關邏輯在 `backend/app/main.py` 的 `run_schedulers`：關閉時不啟動 `AutoSyncScheduler` 與 13F 排程；回測的 `job_worker` 不受影響，照常運作。

啟用後的工作（`GET /api/v1/sync/scheduler` 可看 `running` 與 `jobs`）：

| 工作 id | 時間 | 來源 |
|---|---|---|
| `catchup_sync` | 每 2 小時整點（Asia/Taipei） | `backend/app/modules/sync_manager/auto_scheduler.py:75` |
| `daily_sync` | 每日 17:30（Asia/Taipei） | 同上 `:47` |
| `tw_institutional_postclose` | 每日 17:35（Asia/Taipei） | 同上 `:64` |
| `etf_nav_sync` | 每日 17:35（Asia/Taipei） | 同上 `:89` |
| `best_four_point_scan` | 每日 17:40（Asia/Taipei） | 同上 `:106` |
| `13f_pro_daily` | 每日 06:00 UTC（台北 14:00） | `backend/app/scheduler/__init__.py:95` |
| `13f_basic_weekly` | 每週日 06:00 UTC（台北 14:00） | 同上 `:106` |
| `alerts_pro_hourly` | 每小時整點（UTC，台北時間也是整點） | 同上 `:127` |
| `alerts_basic_six_hourly` | 0、6、12、18 點 UTC（台北 8、14、20、2 點） | 同上 `:138` |

13F 與警示排程用 UTC（`backend/app/scheduler/__init__.py:64` `AsyncIOScheduler(timezone="UTC")`）；`AutoSyncScheduler` 的五個工作明確指定 `Asia/Taipei`。

注意：打開排程後，每次同步完成會透過 st-notify 發 Telegram（第 11 節）；沒有 FinMind token 或網路時同步會失敗並記錄在 `sync/status`。

## 11. 通知（Telegram）

同步通知與 13F 通知走共用套件 st-notify：token 讀主機上的 `~/.config/st-notify/token`，chat_id 與 topic（"uni-seeker"）由 st-notify 管理（`backend/app/config.py` 的 Telegram 註解；使用處在 `backend/app/modules/sync_manager/scheduler.py`、`backend/app/modules/notifications/dispatcher.py`）。

**新機器要自己放 token。** st-notify 找 token 的順序（`st-notify/README.md` 的 Token 一節，在 `/Users/stanley/stanley-project/st-notify/README.md` 第 20-30 行）：

1. 呼叫時明確傳入的 token
2. 環境變數 `TELEGRAM_BOT_TOKEN`（CI、容器用）
3. 檔案 `~/.config/st-notify/token`（日常用）

建檔：

```bash
mkdir -p ~/.config/st-notify
printf '%s' '<token>' > ~/.config/st-notify/token
chmod 600 ~/.config/st-notify/token
```

這台 Mac 的檔案是 1 行、46 bytes、權限 `-rw-------`（驗證 2026-12-08）。token 本身是 Telegram bot token（向 BotFather 取得）。這個 token 的備份位置沒有紀錄；換機時從這個檔複製過去，檔案遺失就到 BotFather 重新產生一個 token。

- **本機模式**：後端直接跑在主機上，讀得到上述 token 檔，通知可用。
- **docker 模式：目前不會發。** 容器讀不到主機的 `~/.config/st-notify/token`，compose 也沒有掛載它（`docker-compose.yml` 的 volumes 只有 backend 與 AAE 套件）。容器化的做法是用環境變數 `TELEGRAM_BOT_TOKEN`，但 compose 目前沒有把它傳進 backend 容器（`environment:` 傳的是 `UNI_TELEGRAM_BOT_TOKEN`，且 `config.py` 註明這個不被讀取）；改法與是否生效：未驗證。發送失敗的訊息會存到 `data/telegram_dead_letter.jsonl`（`telegram_dead_letter_path`），不會遺失，但也不會送出。
- `.env` 的 `TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID` 現在沒有作用（第 7 節）。

## 12. 常見問題

| 症狀 | 原因與處理 |
|---|---|
| `docker compose up` 報 `Set POSTGRES_PASSWORD in .env` 或 `Set JWT_SECRET_KEY in .env` | 根目錄 `.env` 不存在或這兩行被刪掉。`cp .env.example .env` 後不會報錯，但會用佔位密碼，要改掉，見第 5.1 節（docker 目前 build 失敗，見第 5 節） |
| `bind: address already in use` | 連接埠被占用。本機模式換 `--port`；docker 見第 5.2 節 |
| 後端啟動後 DB 認證失敗，或 `database "..." does not exist` | 沒建 `backend/.env`。`config.py:14` 有預設連線字串 `postgresql+asyncpg://postgres:postgres@localhost:5432/uni_seeker`，所以不會報「缺變數」，而是用這組預設去連。建 `backend/.env`（第 4.2 節）並確認資料庫已 `createdb`（第 4.3 節） |
| 登入、註冊或驗證 token 時失敗，log 出現 `RuntimeError: JWT_SECRET_KEY is not set` | `UNI_JWT_SECRET_KEY` 沒設。後端啟動不會檢查，只有簽發或驗證 token 時才拋出（`backend/app/auth.py:23-28`，呼叫點 `:43`、`:49`）。HTTP 狀態碼：未驗證。寫進 `backend/.env`（第 4.2 節） |
| 前端畫面空白、`Failed to fetch`／CORS 錯誤 | 後端埠改了但沒設 `API_URL`／`NEXT_PUBLIC_API_URL`；或前端不在 3000／3001／3002 上（CORS 白名單，第 4.5 節） |
| 頁面有結構但沒有資料 | 資料庫空的或過期。看 `GET /api/v1/health/data`，再依第 9 節手動同步 |
| 後端啟動報 relation "stocks" does not exist | 沒建表。跑 `scripts/init_fresh_db.py`（第 4.3 節）；不要用 `alembic upgrade head` 初始化空 DB |
| `uv sync` 或 docker build 無法 clone 依賴 | AAE 與 st-notify 都是私有 repo，需要 GitHub 存取（第 3.1 節） |
| `GET /sync/scheduler` 回 `running: false`、`jobs: []` | 這是排程關閉時的預期行為，開啟見第 10 節 |
| docker 模式沒收到 Telegram | 預期行為，第 11 節 |
| 本機 `pytest`／CI 紅燈 | 見第 13 節的 CI 說明 |

## 13. 分支與 PR 狀態（2026-12-08）

- `main` 含所有已完成的工作（`origin/main` 最新 commit 時間 2026-12-08 12:09 +0800）。
- 遠端與本機都只剩 `main`。其他分支在 2026-12-08 刪除，名稱與 SHA 記在 `~/stanley-project/archive/` 下的 `uni-seeker-*-branches-*-2026-12-08.txt`。
- 最後刪的兩個分支，內容都已經在 `main`：
  - `feat/schema-wire-w3-market-scanner`（`61f099a`）：第一個 commit（市場資料與掃描器型別）由 PR #72、第二個 commit（回測與策略型別）由 PR #73 合併。
  - `feat/talib-financedb-integration`（`508068b`）：原 PR #114 因 CI 裝不了 TA-Lib 而關閉，同樣功能由 PR #121（CI green redo of #114）合併。
- **CI 現況（owner 已知並接受）**：
  - `main` 的 Backend CI 型別檢查（mypy）自 2026-06-22 起一直失敗。
  - 2026-12-08 起 CI 另外因為 st-notify 變私有而裝不到依賴，且 Playwright 不支援 ubuntu26.04 runner。
  - 合併門檻改為本機 pytest。要恢復 CI 需修上述三項（每項各是獨立工作）。
- 後端本機檢查指令（在 `backend/` 下）：`.venv/bin/ruff check app/ tests/ && .venv/bin/ruff format --check app/ tests/ && .venv/bin/mypy app/ && .venv/bin/pytest -q`。注意 mypy 已知失敗，所以這串會在 mypy 停下；要單跑測試用 `.venv/bin/pytest -q`。
