from pathlib import Path

from pydantic_settings import BaseSettings

# Backend package root — ``backend/`` (this file lives at
# ``backend/app/config.py``). Anchors filesystem defaults to a FIXED
# location regardless of the process cwd, so we never fork a per-cwd
# copy of a sqlite file.
_BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/uni_seeker"
    database_echo: bool = False

    # prediction_engine SQLite store.
    #
    # Historically opened via the RELATIVE URL ``sqlite:///prediction_engine.db``,
    # which resolves against the *current working directory*. Every process /
    # agent-worktree with a different cwd therefore forked its own copy of the
    # DB (an audit found 7 stray copies, 5 of them under .claude/worktrees/*).
    #
    # Pin it to a FIXED absolute path under the backend root instead. Override
    # with the ``UNI_PREDICTION_DB`` env var (env_prefix ``UNI_`` + field name).
    # The value is a plain filesystem path; predictions.py wraps it in the
    # ``sqlite:///`` URL scheme.
    prediction_db: str = str(_BACKEND_ROOT / "prediction_engine.db")

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # TWSE / TPEX
    twse_base_url: str = "https://openapi.twse.com.tw/v1"
    tpex_base_url: str = "https://www.tpex.org.tw/openapi/v1"

    # FinMind
    finmind_api_url: str = "https://api.finmindtrade.com/api/v4"
    finmind_api_token: str = ""

    # Telegram — sync notifications go through the shared st-notify package,
    # which owns the ST-Channel chat_id, the "uni-seeker" topic AND the
    # token (see ~/.config/st-notify/token). Nothing here is read by the
    # sync scheduler; these remain only so a deployed .env still validates.
    telegram_bot_token: str = ""
    # No longer read by any application code — st_notify owns the chat_id
    # since the sync scheduler moved to the shared notifier. Kept so an
    # existing .env carrying it does not fail validation; drop it once the
    # deployed .env files have been cleaned up.
    telegram_chat_id: str = ""
    # Where AsyncNotifier parks messages that failed every retry, so a
    # Telegram outage loses nothing. Relative paths resolve against the
    # process cwd (backend/ under both uvicorn and docker).
    telegram_dead_letter_path: str = "data/telegram_dead_letter.jsonl"

    # The 13F per-user fan-out used to carry its own token copy here.
    # It now resolves through st_notify like everything else (same bot),
    # so no credential is configured in this repo at all. Retained only
    # so a deployed .env still validates.
    uni_telegram_bot_token: str = ""
    # Frontend URL used when building "看詳情" links in TG messages.
    app_url: str = "http://localhost:3000"

    # Security
    jwt_secret_key: str = ""  # MUST set via UNI_JWT_SECRET_KEY env var
    jwt_algorithm: str = "HS256"
    jwt_expire_hours: int = 24

    # App
    app_name: str = "Uni-Seeker"
    debug: bool = False

    # Auth rate limiter (per IP, per /auth endpoint).
    # Production: 5 attempts per 60s. Set to 0 to disable entirely (used by e2e).
    auth_rate_limit_max: int = 5  # UNI_AUTH_RATE_LIMIT_MAX
    auth_rate_limit_window_seconds: float = 60.0  # UNI_AUTH_RATE_LIMIT_WINDOW_SECONDS

    # CORS — additional comma-separated origins to allow on top of the
    # built-in defaults (localhost:3000 / :3001 / :3002 with both
    # localhost & 127.0.0.1 spellings). Empty string disables the
    # extension. Production override should list the prod web origins
    # only — the defaults already cover local dev + e2e.
    #
    # Why an extension list rather than full replacement? Every dev
    # workflow (`npm run dev`, the docker e2e stack, ad-hoc 3001 fallback
    # when 3000 is busy) needs the localhost defaults; making CORS purely
    # env-driven would silently break local UIs whenever the env var is
    # forgotten. The split keeps prod tight without paying that tax.
    cors_extra_origins: str = ""  # UNI_CORS_EXTRA_ORIGINS

    # Feature toggle: when False, require_tier passes all users as PRO
    enable_monetization: bool = False  # UNI_ENABLE_MONETIZATION

    # Stripe configuration
    stripe_secret_key: str = ""  # UNI_STRIPE_SECRET_KEY
    stripe_webhook_secret: str = ""  # UNI_STRIPE_WEBHOOK_SECRET
    stripe_price_id_basic: str = ""  # UNI_STRIPE_PRICE_ID_BASIC
    stripe_price_id_pro: str = ""  # UNI_STRIPE_PRICE_ID_PRO

    # OpenFIGI — CUSIP → ticker resolution for 13F backfill (Phase 3).
    # None / empty → free tier (25 req/min, 10 mappings/call). Auth → 250
    # req/min, 100 mappings/call, 60k/day. Wired by run_cusip_backfill.py
    # when --use-figi is passed.
    openfigi_api_key: str | None = None  # UNI_OPENFIGI_API_KEY

    # SEC EDGAR — required `User-Agent` per SEC fair-use policy. Must
    # contain a real contact email or EDGAR returns 403 at runtime. The
    # default below matches the existing hard-coded fallback inside
    # ``EdgarClient.__init__`` so behaviour is unchanged when the env var
    # is unset; operators SHOULD override per-deployment to their own
    # contact address. Read by the F13 sync task that constructs an
    # ``EdgarClient`` from the scheduler context.
    sec_edgar_user_agent: str = "Uni-Seeker stanly7768@gmail.com"  # UNI_SEC_EDGAR_USER_AGENT

    # ── Email notification channel (Round 14) ─────────────────────────
    #
    # SMTP send-only configuration. We use Python's stdlib ``smtplib`` so
    # no new dependency lands; the operator points us at any SMTP server
    # (Gmail, SendGrid, AWS SES, etc.). All fields default to None /
    # safe values so a missing config short-circuits to a no-op in
    # ``email_sender.send_email`` — never raises into the caller.
    #
    # Why not a third-party HTTP API (Resend / SendGrid)? Adding a dep
    # for a single send path is overkill. SMTP is universal, well
    # understood, and the failure surface (transport + auth + 5xx) is
    # the same shape we already log for Telegram.
    uni_smtp_host: str | None = None  # e.g. smtp.gmail.com
    uni_smtp_port: int = 587  # 587 STARTTLS, 465 SSL, 25 plain
    uni_smtp_user: str | None = None  # SMTP AUTH username
    uni_smtp_password: str | None = None  # SMTP AUTH password / app pwd
    uni_smtp_from_addr: str | None = None  # MAIL FROM (must be set)
    uni_smtp_use_tls: bool = True  # STARTTLS on submission port

    scheduler_enabled: bool = False

    model_config = {"env_prefix": "UNI_", "env_file": ".env"}


settings = Settings()
