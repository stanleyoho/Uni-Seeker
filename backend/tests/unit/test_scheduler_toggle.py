from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock

import pytest

import app.cache
import app.main as main
from app.api.v1.sync import get_scheduler_status
from app.config import Settings
from app.scheduler import get_scheduler


@pytest.fixture(autouse=True)
def _stop_schedulers_after_test():
    yield
    main.auto_scheduler.stop()
    f13 = get_scheduler()
    if f13.running:
        f13.shutdown(wait=False)


def test_scheduler_enabled_defaults_false(monkeypatch):
    monkeypatch.delenv("UNI_SCHEDULER_ENABLED", raising=False)
    assert Settings(_env_file=None).scheduler_enabled is False


def test_scheduler_enabled_reads_env(monkeypatch):
    monkeypatch.setenv("UNI_SCHEDULER_ENABLED", "true")
    assert Settings(_env_file=None).scheduler_enabled is True


async def test_run_schedulers_disabled_starts_nothing():
    async with main.run_schedulers(False):
        assert main.auto_scheduler.is_running is False
        assert get_scheduler().running is False


async def test_run_schedulers_enabled_starts_both():
    async with main.run_schedulers(True):
        assert main.auto_scheduler.is_running is True
        assert get_scheduler().running is True
    await asyncio.sleep(0)
    assert main.auto_scheduler.is_running is False
    assert get_scheduler().running is False


async def test_schedulers_disabled_shutdown_is_clean():
    async with main.run_schedulers(False):
        pass
    assert main.auto_scheduler.is_running is False


async def test_schedulers_disabled_keeps_job_worker(monkeypatch):
    start = AsyncMock()
    stop = AsyncMock()
    monkeypatch.setattr(main.job_worker, "start", start)
    monkeypatch.setattr(main.job_worker, "stop", stop)
    monkeypatch.setattr(main, "configure_logging", lambda **_: None)
    monkeypatch.setattr(main, "init_sentry", lambda **_: None)
    monkeypatch.setattr(app.cache, "close_redis", AsyncMock())
    monkeypatch.setattr(main.settings, "scheduler_enabled", False)

    async with main.lifespan(main.app):
        assert main.auto_scheduler.is_running is False
        assert get_scheduler().running is False

    assert start.await_count == 1
    assert stop.await_count == 1
    assert main.auto_scheduler.is_running is False


async def test_sync_scheduler_status_when_disabled():
    status = await get_scheduler_status()
    assert status.running is False
    assert status.jobs == []
