"""Data-health reporting.

Motivated by the 2026-07-30 incident: for three months every signal said
"healthy" — jobs completed, rows were written, `max(stock_prices.date)`
was recent — while the data was three months stale for all but a handful
of symbols. A freshness check built on `max(date)` reproduces that lie: one
symbol reaching today makes the whole dataset look current.

The metric that does not lie is *coverage at the newest date*: how many of
the active universe actually have a row there. These tests pin that.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import Market
from app.models.price import StockPrice
from app.models.stock import Stock
from app.modules.data_health.service import Verdict, build_report


async def _stock(db: AsyncSession, symbol: str) -> Stock:
    s = Stock(symbol=symbol, name=f"Co{symbol}", market=Market.TW_TWSE)
    db.add(s)
    await db.commit()
    await db.refresh(s)
    return s


async def _price(db: AsyncSession, stock: Stock, day: date) -> None:
    db.add(
        StockPrice(
            stock_id=stock.id,
            date=day,
            open=10,
            high=11,
            low=9,
            close=10,
            volume=1000,
            change=0,
            change_percent=0,
        )
    )
    await db.commit()


def _prices(report) -> object:  # noqa: ANN001 - test helper
    return next(d for d in report.datasets if d.dataset == "prices")


async def test_one_current_symbol_does_not_make_the_dataset_look_healthy(
    db_session: AsyncSession,
) -> None:
    """The exact shape of the incident: max(date) is today, coverage is 1/100."""
    today = date.today()
    current = await _stock(db_session, "2330.TW")
    await _price(db_session, current, today)
    for i in range(9):
        stale = await _stock(db_session, f"11{i:02d}.TW")
        await _price(db_session, stale, today - timedelta(days=90))

    d = _prices(await build_report(db_session, today=today))

    assert d.latest_date == today
    assert d.lag_days == 0, "max(date) alone looks perfectly fresh"
    assert d.symbols_at_latest == 1
    assert d.symbols_total == 10
    assert d.coverage_pct == pytest.approx(10.0)
    assert d.verdict is Verdict.DEGRADED, "coverage, not lag, must drive the verdict"


async def test_full_coverage_is_ok(db_session: AsyncSession) -> None:
    today = date.today()
    for i in range(5):
        s = await _stock(db_session, f"22{i:02d}.TW")
        await _price(db_session, s, today)

    d = _prices(await build_report(db_session, today=today))

    assert d.coverage_pct == pytest.approx(100.0)
    assert d.verdict is Verdict.OK


async def test_empty_table_reports_empty_not_ok(db_session: AsyncSession) -> None:
    await _stock(db_session, "2330.TW")

    d = _prices(await build_report(db_session, today=date.today()))

    assert d.rows == 0
    assert d.latest_date is None
    assert d.verdict is Verdict.EMPTY
    assert d.coverage_pct == 0.0


async def test_old_data_across_the_board_is_stale(db_session: AsyncSession) -> None:
    today = date.today()
    old = today - timedelta(days=60)
    for i in range(3):
        s = await _stock(db_session, f"33{i:02d}.TW")
        await _price(db_session, s, old)

    d = _prices(await build_report(db_session, today=today))

    assert d.lag_days == 60
    assert d.coverage_pct == pytest.approx(100.0)
    assert d.verdict is Verdict.STALE, "full coverage of old data is still unusable"


async def test_median_lag_exposes_the_typical_symbol(db_session: AsyncSession) -> None:
    """Half the universe is at least this far behind — the number a human wants."""
    today = date.today()
    fresh = await _stock(db_session, "2330.TW")
    await _price(db_session, fresh, today)
    for i in range(3):
        s = await _stock(db_session, f"44{i:02d}.TW")
        await _price(db_session, s, today - timedelta(days=30))

    d = _prices(await build_report(db_session, today=today))

    assert d.median_lag_days == 30


async def test_inactive_stocks_are_not_counted_in_the_universe(
    db_session: AsyncSession,
) -> None:
    today = date.today()
    live = await _stock(db_session, "2330.TW")
    await _price(db_session, live, today)
    delisted = await _stock(db_session, "9999.TW")
    delisted.is_active = False
    await db_session.commit()

    d = _prices(await build_report(db_session, today=today))

    assert d.symbols_total == 1
    assert d.verdict is Verdict.OK


async def test_report_lists_known_empty_datasets_rather_than_hiding_them(
    db_session: AsyncSession,
) -> None:
    """A dataset with no rows must still appear — silence reads as fine."""
    report = await build_report(db_session, today=date.today())

    names = {d.dataset for d in report.datasets}
    assert {"prices", "margin", "signal_scans", "price_estimates"} <= names
    assert all(d.verdict is Verdict.EMPTY for d in report.datasets)


async def test_overall_verdict_is_the_worst_dataset(db_session: AsyncSession) -> None:
    today = date.today()
    s = await _stock(db_session, "2330.TW")
    await _price(db_session, s, today)

    report = await build_report(db_session, today=today)

    # prices is OK but every other dataset is empty.
    assert report.overall is Verdict.EMPTY


async def test_report_is_timestamped(db_session: AsyncSession) -> None:
    before = datetime.now(UTC)

    report = await build_report(db_session, today=date.today())

    assert report.generated_at >= before


async def test_symbols_with_no_data_at_all_are_visible(db_session: AsyncSession) -> None:
    """median_lag_days only covers symbols that HAVE data — say how many that is.

    Without this field the median reads as "half the universe is 10 days
    behind" when in truth most of the universe has never been synced at
    all and is simply absent from the calculation.
    """
    today = date.today()
    have = await _stock(db_session, "2330.TW")
    await _price(db_session, have, today - timedelta(days=10))
    for i in range(9):
        await _stock(db_session, f"55{i:02d}.TW")  # no prices at all

    d = _prices(await build_report(db_session, today=today))

    assert d.symbols_with_any_data == 1
    assert d.symbols_total == 10
    assert d.median_lag_days == 10, "median is over the 1 symbol that has data"
    assert "1/10" in d.reason or d.symbols_with_any_data == 1
