# Uni-Seeker

**[English](#english) | [中文](#中文)**

---

<a id="english"></a>

## English

### Overview

Uni-Seeker is a modular **Taiwan + US stock analysis platform** providing price tracking, technical indicators, financial analysis, investment strategy backtesting, and price alerts. Built with a Protocol-based architecture for high extensibility and testability (full suite: 1889 passed, 1 skipped; coverage 80.91%, measured 2026-12-08).

### Features

| Module | Frontend page | Description |
|--------|---------------|-------------|
| Market overview | `/`, `/heatmap` | Index quotes, hot sectors, sector heatmap |
| Stock detail | `/stocks/[symbol]` | Candlestick chart, indicators (RSI, MACD, KD, MA, Bollinger, OBV/VMA), company info, margin trading, monthly revenue, valuation, AI commentary |
| Financial analysis | `/stocks/[symbol]/financials` | Quarterly statements, ratios, health score |
| Screener & scanner | `/research` | Indicator-condition screener (AND/OR DSL), signal scanner, Best Four Buy/Sell Points |
| Low-base ranking | `/research/low-base` | Undervalued stocks by industry valuation |
| ETF arbitrage | `/research/etf-arbitrage` | ETF estimated NAV vs. price premium/discount |
| TW institutional flows | `/institutional/daily-flows` | Daily foreign / trust / dealer net buy-sell per stock |
| 13F holdings | `/institutional` | US institutional 13F filers and holdings (SEC EDGAR) |
| Watchlist & holdings | `/portfolio`, `/portfolio/watchlist`, `/holdings` | Watchlist with CSV import/export, accounts, trades, dividends, rebalancing |
| Backtesting | `/portfolio/backtest`, `/portfolio/test` | Single-strategy and portfolio backtests with history (async job worker) |
| Trading journal | `/journal` | Accounts, groups, per-trade log |
| Alerts & notifications | `/alerts`, `/settings/*` | Alert rules, notification preferences, audit log, Telegram via st-notify |
| Auth | `/login` | JWT login/register, user tiers (free/basic/pro) |
| Background sync | (API only) | FinMind / TWSE / TPEX / EDGAR sync; **disabled by default** (`UNI_SCHEDULER_ENABLED`) |

The project is archived (2026-12-08). Page-to-API mapping and data requirements: `docs/use-guide.md`.

### Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), PostgreSQL 16, Redis 7 |
| Frontend | Next.js 16, TypeScript, TailwindCSS, TradingView Lightweight Charts |
| Infra | Docker Compose, GitHub Actions CI, pre-commit (ruff + mypy + pytest) |

### Quick Start

Local development is the supported way to run the project; `docker compose build` currently fails because `st-notify` is now a private repository. See [`docs/use-guide.md`](docs/use-guide.md) (Traditional Chinese) for prerequisites (private repos `adaptive-alpha-engine` and `st-notify`), creating `backend/.env`, bootstrapping the database, starting backend and frontend, loading data, re-enabling the schedulers, and the docker status.

### Documentation

| File | Purpose |
|------|---------|
| `docs/use-guide.md` | How to start, feed data to, and operate the project |
| `docs/design/2026-12-08-archive-and-use-guide.md` | Why the project was archived and what changed |
| `docs/design/2026-12-08-archive-and-use-guide-plan.md` | Implementation plan of the archive work |
| `docs/REQUIREMENTS.md` | Requirements |
| `docs/data_dictionary.md` | Data dictionary |
| `docs/api_page_mapping.md` | Page-to-API mapping (last updated 2026-05-26, partly outdated) |
| `docs/adr/` | Architecture decision records |

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/prices/{symbol}` | Get stock prices (paginated) |
| GET | `/api/v1/indicators/` | List available indicators |
| POST | `/api/v1/indicators/calculate` | Calculate indicator for a stock |
| POST | `/api/v1/screener/screen` | Screen stocks by indicator conditions |
| GET | `/api/v1/notifications/rules` | List notification rules |
| POST | `/api/v1/notifications/rules` | Create notification rule |
| DELETE | `/api/v1/notifications/rules/{id}` | Delete notification rule |
| GET | `/health` | Health check |

### Data Sources

| Market | Source | Auth | Rate Limit |
|--------|--------|------|-----------|
| TW (Listed) | TWSE OpenAPI | None | ~1 req/day (bulk) |
| TW (OTC) | TPEX OpenAPI | None | ~1 req/day (bulk) |
| TW (Financials) | MOPS | None | 3-5s interval |
| US (Prices) | yfinance | None | ~2000 req/hr |
| US (Financials) | SEC EDGAR | User-Agent | 10 req/s |
| TW (main sync: stock list, prices, margin, PER/PBR, revenue, financials, institutional) | FinMind | API token (`UNI_FINMIND_API_TOKEN`) | App-side limiter, 550 requests (`sync.py`) |

### Project Structure

```
uni-seeker/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # FastAPI routers
│   │   ├── models/          # SQLAlchemy models
│   │   ├── modules/
│   │   │   ├── price_updater/   # DataProvider protocol + implementations
│   │   │   └── indicators/      # Indicator protocol + plugin registry
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   └── main.py          # App factory
│   └── tests/               # 1889 passed, 1 skipped; 80.91% coverage (2026-12-08)
├── frontend/
│   └── src/
│       ├── app/             # Next.js App Router pages
│       ├── components/      # Stock chart (candlestick)
│       └── lib/             # API client
└── docker-compose.yml
```

### Testing

```bash
cd backend
uv run pytest -q                    # Run all tests (or .venv/bin/pytest -q)
uv run pytest -m "not integration"  # Unit tests only
```

Environment setup (`uv sync`, `backend/.env`) is in [`docs/use-guide.md`](docs/use-guide.md).

### License

MIT

---

<a id="中文"></a>

## 中文

### 概述

Uni-Seeker 是一套模組化的**台美股分析平台**，提供股價追蹤、技術指標計算、財報分析、投資策略回測與到價通知功能。採用 Protocol-based 架構設計，確保高擴充性與可測試性（完整測試 1889 passed、1 skipped；覆蓋率 80.91%，2026-12-08 實測）。

### 功能模組

| 模組 | 前端頁面 | 說明 |
|------|----------|------|
| 大盤總覽 | `/`、`/heatmap` | 指數、熱門產業、產業熱力圖 |
| 個股頁 | `/stocks/[symbol]` | K 線、技術指標（RSI、MACD、KD、MA、布林、OBV/VMA）、公司資料、融資融券、月營收、估值、AI 評論 |
| 財報分析 | `/stocks/[symbol]/financials` | 季報、財務比率、健康度評分 |
| 篩選與掃描 | `/research` | 指標條件篩選（AND/OR DSL）、訊號掃描、四大買賣點 |
| 低基期排行 | `/research/low-base` | 以產業估值找低估個股 |
| ETF 折溢價 | `/research/etf-arbitrage` | ETF 預估淨值與市價折溢價 |
| 三大法人 | `/institutional/daily-flows` | 外資、投信、自營商每日買賣超 |
| 13F 持股 | `/institutional` | 美國機構 13F 申報人與持股（SEC EDGAR） |
| 自選與持股 | `/portfolio`、`/portfolio/watchlist`、`/holdings` | 自選股（CSV 匯入匯出）、帳戶、交易、股利、再平衡 |
| 回測 | `/portfolio/backtest`、`/portfolio/test` | 單一策略與組合回測、歷史記錄（背景工作） |
| 交易日誌 | `/journal` | 帳戶、分組、逐筆交易 |
| 警示與通知 | `/alerts`、`/settings/*` | 警示規則、通知偏好、稽核紀錄、經 st-notify 發 Telegram |
| 用戶認證 | `/login` | JWT 登入/註冊、訂閱分級（free/basic/pro） |
| 背景同步 | （僅 API） | FinMind / TWSE / TPEX / EDGAR 同步；**預設關閉**（`UNI_SCHEDULER_ENABLED`） |

專案已於 2026-12-08 封存。頁面與 API 對照、所需資料見 `docs/use-guide.md`。

### 技術棧

| 層級 | 技術 |
|------|------|
| 後端 | Python 3.12、FastAPI、SQLAlchemy 2.0（async）、PostgreSQL 16、Redis 7 |
| 前端 | Next.js 16、TypeScript、TailwindCSS、TradingView K 線圖 |
| 基建 | Docker Compose、GitHub Actions CI、pre-commit（ruff + mypy + pytest） |

### 快速開始

支援的啟動方式是本機開發；`docker compose build` 目前會失敗（`st-notify` 已變私有 repo）。請看 [`docs/use-guide.md`](docs/use-guide.md)：前置需求（私有 repo `adaptive-alpha-engine`、`st-notify`）、建立 `backend/.env`、建資料庫、啟動後端與前端、灌資料、重新打開排程、docker 現況。

### 文件導覽

| 檔案 | 用途 |
|------|------|
| `docs/use-guide.md` | 怎麼啟動、灌資料、操作 |
| `docs/design/2026-12-08-archive-and-use-guide.md` | 為什麼封存、這次改了什麼 |
| `docs/design/2026-12-08-archive-and-use-guide-plan.md` | 封存工作的實作計畫 |
| `docs/REQUIREMENTS.md` | 需求文件 |
| `docs/data_dictionary.md` | 資料字典 |
| `docs/api_page_mapping.md` | 頁面與 API 對照（2026-05-26 後未更新，部分過時） |
| `docs/adr/` | 架構決策記錄 |

### API 端點

| 方法 | 端點 | 說明 |
|------|------|------|
| GET | `/api/v1/prices/{symbol}` | 取得股價資料（分頁） |
| GET | `/api/v1/indicators/` | 列出可用指標 |
| POST | `/api/v1/indicators/calculate` | 計算指定股票的技術指標 |
| POST | `/api/v1/screener/screen` | 依指標條件篩選股票 |
| GET | `/api/v1/notifications/rules` | 列出通知規則 |
| POST | `/api/v1/notifications/rules` | 建立通知規則 |
| DELETE | `/api/v1/notifications/rules/{id}` | 刪除通知規則 |
| GET | `/health` | 健康檢查 |

### 資料來源

| 市場 | 來源 | 認證 | 頻率限制 |
|------|------|------|----------|
| 台股（上市） | TWSE OpenAPI | 免費 | 每日批量取一次 |
| 台股（上櫃） | TPEX OpenAPI | 免費 | 每日批量取一次 |
| 台股（財報） | 公開資訊觀測站 | 免費 | 3-5 秒間隔 |
| 美股（股價） | yfinance | 免費 | ~2000 次/小時 |
| 美股（財報） | SEC EDGAR | User-Agent | 10 次/秒 |
| 台股（主要同步：股票清單、股價、融資融券、本益比/淨值比、營收、財報、法人） | FinMind | API token（`UNI_FINMIND_API_TOKEN`） | 程式端限流 550 次（`sync.py`） |

### 測試

```bash
cd backend
uv run pytest -q                    # 執行所有測試（或 .venv/bin/pytest -q）
uv run pytest -m "not integration"  # 僅執行單元測試
```

環境準備（`uv sync`、`backend/.env`）見 [`docs/use-guide.md`](docs/use-guide.md)。

### 授權

MIT
