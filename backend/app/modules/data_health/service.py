"""Is the data actually usable?

The 2026-07-30 incident was not a job failure — every job "completed",
rows were written every night, and `max(stock_prices.date)` looked
current. The data was nonetheless three months stale for all but a
handful of symbols, and nothing in the system said so.

The lesson encoded here: **freshness of the newest row is not health**.
One symbol reaching today makes `max(date)` look perfect while 3,000
others sit months behind. The number that cannot be faked is *coverage at
the newest date* — how much of the active universe actually has a row
there — backed by the median symbol's lag, which answers "how far behind
is a typical stock" rather than "how far behind is the best one".

Verdicts are deliberately pessimistic: a dataset is OK only when it is
both current and broadly covered. Everything else names the specific way
it is unusable, so the caller never has to interpret raw numbers.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.price import StockPrice
from app.models.stock import Stock

# A dataset needs this much of the active universe present on its newest
# date before it is fit to make decisions from. Well below 100% on
# purpose: suspended and newly listed symbols legitimately miss days.
_COVERAGE_OK_PCT = 80.0

# TWSE closes for at most ~5 consecutive days (Lunar New Year), so a lag
# beyond that is a pipeline problem rather than a quiet market.
_MAX_ACCEPTABLE_LAG_DAYS = 5


class Verdict(enum.StrEnum):
    """How usable a dataset is, worst-last so ``max`` picks the worst."""

    OK = "ok"
    DEGRADED = "degraded"
    STALE = "stale"
    EMPTY = "empty"


# Ordering used to roll individual datasets up into one overall verdict.
_SEVERITY = {Verdict.OK: 0, Verdict.DEGRADED: 1, Verdict.STALE: 2, Verdict.EMPTY: 3}


@dataclass(frozen=True)
class DatasetHealth:
    dataset: str
    table: str
    rows: int
    latest_date: date | None
    lag_days: int | None
    symbols_at_latest: int
    symbols_with_any_data: int
    symbols_total: int
    coverage_pct: float
    median_lag_days: int | None
    verdict: Verdict
    reason: str


@dataclass(frozen=True)
class DataHealthReport:
    generated_at: datetime
    universe: int
    overall: Verdict
    datasets: list[DatasetHealth] = field(default_factory=list)


@dataclass(frozen=True)
class _Source:
    """Where a dataset's rows and their per-symbol dates come from."""

    dataset: str
    table: str
    date_column: object
    symbol_column: object
    entity: object


def _sources() -> list[_Source]:
    # Imported here rather than at module scope: several of these models
    # pull in heavier module trees, and this function runs once per report.
    from app.models.margin import MarginTrading
    from app.models.price_estimate import PriceEstimate
    from app.models.signal_scan import SignalScanRecord

    return [
        _Source("prices", "stock_prices", StockPrice.date, StockPrice.stock_id, StockPrice),
        _Source(
            "margin", "margin_trading", MarginTrading.date, MarginTrading.stock_id, MarginTrading
        ),
        _Source(
            "signal_scans",
            "signal_scans",
            SignalScanRecord.scan_date,
            SignalScanRecord.symbol,
            SignalScanRecord,
        ),
        _Source(
            "price_estimates",
            "price_estimates",
            PriceEstimate.date,
            PriceEstimate.stock_id,
            PriceEstimate,
        ),
    ]


def _classify(
    rows: int,
    lag_days: int | None,
    coverage_pct: float,
    symbols_at_latest: int,
    symbols_total: int,
) -> tuple[Verdict, str]:
    if rows == 0:
        return Verdict.EMPTY, "資料表沒有任何資料"
    if lag_days is not None and lag_days > _MAX_ACCEPTABLE_LAG_DAYS:
        return Verdict.STALE, f"最新資料已落後 {lag_days} 天"
    if coverage_pct < _COVERAGE_OK_PCT:
        return (
            Verdict.DEGRADED,
            f"只有 {symbols_at_latest}/{symbols_total} 檔追到最新日期"
            f"（{coverage_pct:.1f}%），其餘落後",
        )
    return Verdict.OK, f"{symbols_at_latest}/{symbols_total} 檔為最新"


async def _per_symbol_lags(db: AsyncSession, src: _Source, today: date) -> tuple[int, int | None]:
    """Return (symbols holding any row, median lag over those symbols).

    The median answers "how far behind is a typical symbol", which a
    global max() cannot. It necessarily covers only symbols that have
    data — a never-synced symbol has no date to measure — so the count is
    returned alongside it. Reporting the median without that count would
    reproduce the very failure this module exists to catch: 480 symbols
    averaging 10 days behind reads as healthy until you notice the other
    2,634 have nothing at all.

    Computed in Python over one row per symbol: the universe is a few
    thousand rows, and percentile_cont is unavailable on SQLite.
    """
    per_symbol: Select = select(func.max(src.date_column)).group_by(src.symbol_column)
    latest_dates = [d for d in (await db.execute(per_symbol)).scalars().all() if d is not None]
    if not latest_dates:
        return 0, None
    lags = sorted((today - d).days for d in latest_dates)
    return len(latest_dates), lags[len(lags) // 2]


async def _dataset_health(
    db: AsyncSession, src: _Source, today: date, universe: int
) -> DatasetHealth:
    rows = (await db.execute(select(func.count()).select_from(src.entity))).scalar_one()
    latest = (await db.execute(select(func.max(src.date_column)))).scalar_one()

    symbols_at_latest = 0
    lag_days: int | None = None
    if latest is not None:
        lag_days = (today - latest).days
        symbols_at_latest = (
            await db.execute(
                select(func.count(func.distinct(src.symbol_column))).where(
                    src.date_column == latest
                )
            )
        ).scalar_one()

    symbols_with_any_data, median_lag = await _per_symbol_lags(db, src, today)
    coverage = (symbols_at_latest / universe * 100) if universe else 0.0
    verdict, reason = _classify(rows, lag_days, coverage, symbols_at_latest, universe)

    return DatasetHealth(
        dataset=src.dataset,
        table=src.table,
        rows=rows,
        latest_date=latest,
        lag_days=lag_days,
        symbols_at_latest=symbols_at_latest,
        symbols_with_any_data=symbols_with_any_data,
        symbols_total=universe,
        coverage_pct=round(coverage, 1),
        median_lag_days=median_lag,
        verdict=verdict,
        reason=reason,
    )


async def build_report(db: AsyncSession, today: date | None = None) -> DataHealthReport:
    """Assess every tracked dataset against the active stock universe.

    *today* is injectable so callers (and tests) control the reference
    date rather than depending on wall-clock.
    """
    today = today or datetime.now(UTC).date()
    universe = (
        await db.execute(select(func.count()).select_from(Stock).where(Stock.is_active.is_(True)))
    ).scalar_one()

    datasets = [await _dataset_health(db, src, today, universe) for src in _sources()]
    overall = max((d.verdict for d in datasets), key=lambda v: _SEVERITY[v], default=Verdict.EMPTY)

    return DataHealthReport(
        generated_at=datetime.now(UTC),
        universe=universe,
        overall=overall,
        datasets=datasets,
    )


__all__ = [
    "DataHealthReport",
    "DatasetHealth",
    "Verdict",
    "build_report",
]
