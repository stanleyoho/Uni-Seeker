"""Notification honesty tests for SyncScheduler.

Background (2026-07-30 incident): the daily Telegram message reported
``stock_info: 2748 筆`` for three months while the per-task detail said
``未變動 2748`` — i.e. nothing actually changed and no price data was
landing at all. The message read as a green light, so a total sync failure
went unnoticed. These tests pin the reporting contract that makes a silent
no-op visibly a no-op.
"""

from __future__ import annotations

from datetime import date, timedelta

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


def test_freshness_line_flags_stale_price_data() -> None:
    stale = date(2026, 4, 30)
    today = date(2026, 7, 30)

    line = SyncScheduler._format_freshness(latest=stale, today=today)

    assert "2026-04-30" in line
    assert "91" in line
    assert "⚠️" in line


def test_freshness_line_is_clean_when_data_is_current() -> None:
    today = date(2026, 7, 30)
    line = SyncScheduler._format_freshness(latest=today - timedelta(days=1), today=today)

    assert "⚠️" not in line


def test_freshness_line_handles_no_data_at_all() -> None:
    line = SyncScheduler._format_freshness(latest=None, today=date(2026, 7, 30))

    assert "⚠️" in line
    assert "無資料" in line
