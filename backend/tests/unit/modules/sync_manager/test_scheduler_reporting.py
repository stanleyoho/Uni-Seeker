"""Notification honesty tests for SyncScheduler.

Background (2026-07-30 incident): the daily Telegram message reported
``stock_info: 2748 筆`` for three months while the per-task detail said
``未變動 2748`` — i.e. nothing actually changed and no price data was
landing at all. The message read as a green light, so a total sync failure
went unnoticed. These tests pin the reporting contract that makes a silent
no-op visibly a no-op.
"""

from __future__ import annotations

from datetime import date

from app.modules.data_health.service import DatasetHealth, Verdict
from app.modules.sync_manager.scheduler import SyncScheduler
from app.modules.sync_manager.tasks.base import SyncResult


def _scheduler() -> SyncScheduler:
    return SyncScheduler()


def test_unchanged_rows_are_not_reported_as_new_data() -> None:
    r = SyncResult(
        dataset="stock_info",
        stocks_processed=2748,
        records_synced=2748,
        stopped_reason="completed",
        details={"新增": 0, "未變動": 2748},
    )

    msg = _scheduler()._format_results([r])

    assert "實際新增/變更 0" in msg
    assert "掃過 2748" in msg


def test_effective_zero_run_is_flagged_even_when_every_task_completed() -> None:
    results = [
        SyncResult(
            dataset="stock_info",
            stocks_processed=2748,
            records_synced=2748,
            stopped_reason="completed",
            details={"未變動": 2748},
        ),
        SyncResult(dataset="prices", stocks_processed=549, stopped_reason="completed"),
    ]

    msg = _scheduler()._format_results(results)

    assert "0 筆新資料" in msg
    assert "⚠️" in msg


def test_genuine_new_data_is_reported_without_the_alert() -> None:
    results = [
        SyncResult(
            dataset="prices",
            stocks_processed=120,
            records_synced=3400,
            stopped_reason="completed",
        )
    ]

    msg = _scheduler()._format_results(results)

    assert "3400" in msg
    assert "本輪 0 筆新資料" not in msg


def test_freshness_line_reports_coverage_not_just_the_newest_row() -> None:
    """One current symbol must not read as a healthy dataset.

    The first version of this line used max(stock_prices.date) and would
    have rendered the incident state as "落後 0 天" — the same green light
    that hid the outage for three months.
    """
    line = SyncScheduler._format_freshness(
        DatasetHealth(
            dataset="prices",
            table="stock_prices",
            rows=667199,
            latest_date=date(2026, 7, 30),
            lag_days=0,
            symbols_at_latest=48,
            symbols_with_any_data=480,
            symbols_total=3114,
            coverage_pct=1.5,
            median_lag_days=91,
            verdict=Verdict.DEGRADED,
            reason="只有 48/3114 檔追到最新日期（1.5%），其餘落後",
        )
    )

    assert "48/3114" in line
    assert "⚠️" in line
    assert "0 天" not in line, "the misleading max(date) lag must not be the headline"


def test_freshness_line_is_clean_when_coverage_is_broad() -> None:
    line = SyncScheduler._format_freshness(
        DatasetHealth(
            dataset="prices",
            table="stock_prices",
            rows=999,
            latest_date=date(2026, 7, 30),
            lag_days=0,
            symbols_at_latest=3000,
            symbols_with_any_data=3000,
            symbols_total=3114,
            coverage_pct=96.3,
            median_lag_days=0,
            verdict=Verdict.OK,
            reason="3000/3114 檔為最新",
        )
    )

    assert "⚠️" not in line
    assert "3000/3114" in line


def test_freshness_line_handles_no_data_at_all() -> None:
    line = SyncScheduler._format_freshness(
        DatasetHealth(
            dataset="prices",
            table="stock_prices",
            rows=0,
            latest_date=None,
            lag_days=None,
            symbols_at_latest=0,
            symbols_with_any_data=0,
            symbols_total=3114,
            coverage_pct=0.0,
            median_lag_days=None,
            verdict=Verdict.EMPTY,
            reason="資料表沒有任何資料",
        )
    )

    assert "⚠️" in line
    assert "無資料" in line


def test_median_lag_is_surfaced_when_symbols_are_behind() -> None:
    """ "Half your universe is 91 days behind" is the sentence that matters."""
    line = SyncScheduler._format_freshness(
        DatasetHealth(
            dataset="prices",
            table="stock_prices",
            rows=1,
            latest_date=date(2026, 7, 30),
            lag_days=0,
            symbols_at_latest=48,
            symbols_with_any_data=480,
            symbols_total=3114,
            coverage_pct=1.5,
            median_lag_days=91,
            verdict=Verdict.DEGRADED,
            reason="x",
        )
    )

    assert "91" in line
