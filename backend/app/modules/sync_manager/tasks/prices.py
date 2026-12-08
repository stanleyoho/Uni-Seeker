"""Sync task: daily stock prices (TaiwanStockPrice)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

import structlog
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.price import StockPrice
from app.models.stock import Stock
from app.models.sync_state import SyncState
from app.modules.finmind.client import FinMindClient, FinMindRateLimitError
from app.modules.finmind.symbols import to_finmind_id
from app.modules.sync_manager.rate_limiter import RateLimiter
from app.modules.sync_manager.tasks.base import SyncResult, SyncTask

logger = structlog.get_logger()


def _as_utc(value: datetime) -> datetime:
    """Return *value* as an aware UTC datetime.

    Postgres hands back tz-aware values for ``DateTime(timezone=True)``, but
    SQLite (the default test backend) drops the offset and returns a naive
    datetime. Stored values are always written as UTC, so a missing tzinfo
    can safely be read as UTC rather than crashing the comparison.
    """
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


class PriceSyncTask(SyncTask):
    """Synchronise daily OHLCV prices for all tracked stocks.

    Two guards exist because of the 2026-07-30 silent-sync incident, where
    the whole 550-call FinMind budget was being spent on symbols the API has
    no data for at all (delisted TDRs, 興櫃, 受益證券):

    ``EMPTY_WINDOW_THRESHOLD``
        How wide a requested window has to be before an empty answer counts
        as evidence the *symbol* is dead rather than the *day* being quiet.
        Asking for two years of history and getting nothing back means the
        symbol has no data; asking for yesterday and getting nothing back
        just means yesterday was a weekend.

    ``EMPTY_RETRY_COOLDOWN``
        How long such a symbol is parked before we spend another call on it.
    """

    dataset_name = "prices"

    EMPTY_WINDOW_THRESHOLD = timedelta(days=30)
    EMPTY_RETRY_COOLDOWN = timedelta(days=7)

    async def run(
        self,
        db: AsyncSession,
        rate_limiter: RateLimiter,
        batch_size: int = 50,
    ) -> SyncResult:
        result = SyncResult(dataset=self.dataset_name)
        today = datetime.now(tz=ZoneInfo("Asia/Taipei")).date()
        now_utc = datetime.now(UTC)

        # -- load existing sync states keyed by stock_id ------------------
        sync_q = await db.execute(select(SyncState).where(SyncState.dataset == self.dataset_name))
        sync_map: dict[int | None, SyncState] = {s.stock_id: s for s in sync_q.scalars().all()}

        # -- load all active stocks, stalest first ------------------------
        # Ordering deliberately does NOT use ``Stock.id``: the lowest ids in
        # this universe are bond ETFs / 受益證券 / 興櫃 with no price data,
        # so an id-ordered queue spent the entire rate budget on them and
        # never reached a liquid stock. Never-synced symbols rank first,
        # then the longest-stale ones, so every symbol rotates through.
        stocks_q = await db.execute(select(Stock).where(Stock.is_active.is_(True)))
        stocks = sorted(
            stocks_q.scalars().all(),
            key=lambda s: (
                (state := sync_map.get(s.id)) is not None and state.last_synced_date is not None,
                (state.last_synced_date if state and state.last_synced_date else date.min),
                s.id,
            ),
        )

        if not stocks:
            result.stopped_reason = "completed"
            return result

        client = FinMindClient(
            token=settings.finmind_api_token,
            base_url=settings.finmind_api_url,
        )

        processed = 0
        cooldown_skipped = 0
        for stock in stocks:
            # Determine start_date from last sync state
            state = sync_map.get(stock.id)
            if state and state.last_synced_date and state.last_synced_date >= today:
                continue  # already up to date

            # Park symbols that answered an entire history window with zero
            # rows. Without this they re-consume one call *every* run forever,
            # because an empty answer can no longer advance their cursor.
            if (
                state is not None
                and state.status == "empty"
                and state.last_run_at is not None
                and now_utc - _as_utc(state.last_run_at) < self.EMPTY_RETRY_COOLDOWN
            ):
                cooldown_skipped += 1
                continue

            start_date = (
                (state.last_synced_date + timedelta(days=1))
                if state and state.last_synced_date
                else date(2020, 1, 1)
            )

            data_id = to_finmind_id(stock.symbol)

            # -- acquire rate-limit permit --------------------------------
            if not await rate_limiter.wait_and_acquire(timeout=30):
                result.stopped_reason = "rate_limit"
                logger.warning("price_sync_rate_limit", stock=stock.symbol)
                break

            try:
                raw = await client.fetch(
                    dataset="TaiwanStockPrice",
                    data_id=data_id,
                    start_date=start_date.isoformat(),
                    end_date=today.isoformat(),
                )
            except FinMindRateLimitError:
                result.stopped_reason = "rate_limit"
                logger.warning("price_sync_api_rate_limit", stock=stock.symbol)
                break
            except Exception as exc:
                logger.error(
                    "price_sync_fetch_error",
                    stock=stock.symbol,
                    error=str(exc),
                )
                result.errors += 1
                result.error_details.append(f"{stock.symbol}: {exc}")
                continue

            # -- classify an empty response -------------------------------
            # A wide window that comes back empty means the symbol itself has
            # no data upstream. Record that as ``status="empty"`` and leave
            # the cursor where it is: advancing it would manufacture fake
            # progress (one day per run, forever) while never catching up.
            # A narrow window coming back empty is ordinary — weekends,
            # holidays, a suspended session — so the cursor still moves.
            if not raw and (today - start_date) >= self.EMPTY_WINDOW_THRESHOLD:
                logger.info(
                    "price_sync_symbol_empty",
                    stock=stock.symbol,
                    data_id=data_id,
                    window_start=start_date.isoformat(),
                    cooldown_days=self.EMPTY_RETRY_COOLDOWN.days,
                )
                await self._mark_empty(db, stock.id, state, start_date)
                sync_map[stock.id] = await self._reload_state(db, stock.id)
                processed += 1
                result.stocks_processed = processed
                continue

            # -- upsert price rows ----------------------------------------
            max_date = start_date
            for row in raw:
                try:
                    row_date = date.fromisoformat(row["date"])
                    open_val = Decimal(str(row["open"]))
                    high_val = Decimal(str(row["max"]))
                    low_val = Decimal(str(row["min"]))
                    close_val = Decimal(str(row["close"]))
                    volume = int(row["Trading_Volume"])
                    change = Decimal(str(row.get("spread", 0)))
                except (KeyError, ValueError, InvalidOperation) as exc:
                    logger.warning(
                        "price_sync_skip_row",
                        stock=stock.symbol,
                        error=str(exc),
                    )
                    continue

                # Compute change_percent
                prev_close = close_val - change if change else None
                change_pct = (
                    (change / prev_close * 100) if prev_close and prev_close != 0 else Decimal("0")
                )

                stmt = pg_insert(StockPrice).values(
                    stock_id=stock.id,
                    date=row_date,
                    open=open_val,
                    high=high_val,
                    low=low_val,
                    close=close_val,
                    volume=volume,
                    change=change,
                    change_percent=change_pct,
                )
                stmt = stmt.on_conflict_do_nothing(
                    constraint="uq_stock_prices_stock_id_date",
                )
                await db.execute(stmt)
                result.records_synced += 1
                if row_date > max_date:
                    max_date = row_date

            # -- update sync state for this stock -------------------------
            now = datetime.now(UTC)
            sync_stmt = pg_insert(SyncState).values(
                dataset=self.dataset_name,
                stock_id=stock.id,
                last_synced_date=max_date,
                last_run_at=now,
                status="completed",
                records_synced=result.records_synced,
                error_message=None,
            )
            sync_stmt = sync_stmt.on_conflict_do_update(
                index_elements=["dataset", "stock_id"],
                index_where=text("stock_id IS NOT NULL"),
                set_={
                    "last_synced_date": max_date,
                    "last_run_at": now,
                    "status": "completed",
                    "records_synced": sync_stmt.excluded.records_synced,
                    "error_message": None,
                },
            )
            await db.execute(sync_stmt)
            await db.commit()

            processed += 1
            result.stocks_processed = processed

            # Pause every batch_size stocks to avoid overwhelming the DB
            if processed % batch_size == 0:
                logger.info(
                    "price_sync_batch_checkpoint",
                    processed=processed,
                    remaining=rate_limiter.remaining,
                )
                if rate_limiter.remaining < 5:
                    result.stopped_reason = "rate_limit"
                    break

        if result.stopped_reason is None:
            result.stopped_reason = "completed"

        if cooldown_skipped:
            result.details["cooldown_skipped"] = cooldown_skipped

        logger.info(
            "price_sync_finished",
            stocks_processed=result.stocks_processed,
            records=result.records_synced,
            cooldown_skipped=cooldown_skipped,
            stopped=result.stopped_reason,
        )
        return result

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    async def _mark_empty(
        self,
        db: AsyncSession,
        stock_id: int,
        state: SyncState | None,
        window_start: date,
    ) -> None:
        """Flag *stock_id* as having no upstream data, without moving its cursor.

        ``last_run_at`` is refreshed so the cooldown clock starts now;
        ``last_synced_date`` is carried over untouched (``None`` stays
        ``None``) so a later successful run still fetches the full history.
        """
        now = datetime.now(UTC)
        keep_cursor = state.last_synced_date if state else None
        note = f"no rows from {window_start.isoformat()}"
        stmt = pg_insert(SyncState).values(
            dataset=self.dataset_name,
            stock_id=stock_id,
            last_synced_date=keep_cursor,
            last_run_at=now,
            status="empty",
            records_synced=0,
            error_message=note,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["dataset", "stock_id"],
            index_where=text("stock_id IS NOT NULL"),
            set_={
                "last_run_at": now,
                "status": "empty",
                "error_message": note,
            },
        )
        await db.execute(stmt)
        await db.commit()

    async def _reload_state(self, db: AsyncSession, stock_id: int) -> SyncState:
        q = await db.execute(
            select(SyncState).where(
                SyncState.dataset == self.dataset_name,
                SyncState.stock_id == stock_id,
            )
        )
        return q.scalar_one()
