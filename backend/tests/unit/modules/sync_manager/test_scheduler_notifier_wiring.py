"""Sync notifications route through the shared st-notify package.

Uni-Seeker used to keep its own ``TelegramNotifier`` pointed at a private
DM, which meant the ST-Channel chat_id lived in two places and this
service was the only one not covered by st_notify's token redaction.
Notifications now go to the ``uni-seeker`` forum topic like every other
project's.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pytest
from st_notify import TOPICS, AsyncNotifier

from app.modules.sync_manager.scheduler import UNI_SEEKER_TOPIC, SyncScheduler


def test_topic_constant_is_registered_in_the_shared_map() -> None:
    """Guard against a typo silently falling back to the General topic."""
    assert UNI_SEEKER_TOPIC in TOPICS


def test_notifier_is_the_shared_async_notifier(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "1111111111:TESTTESTTESTTESTTESTTESTTEST")

    s = SyncScheduler()

    assert isinstance(s._notifier, AsyncNotifier)


def test_no_notifier_when_no_token_is_configured_anywhere(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Token-less runs stay notification-free rather than erroring."""
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.setenv("ST_NOTIFY_TOKEN_FILE", str(tmp_path / "absent"))

    assert SyncScheduler()._notifier is None


def test_token_comes_from_the_shared_file_without_local_config(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """No UNI_TELEGRAM_BOT_TOKEN needed — st_notify owns the credential.

    Pinning this stops the .env copy creeping back: a second copy is what
    made rotation a three-file edit that failed silently when missed.
    """
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    shared = tmp_path / "token"
    shared.write_text("3333333333:FROMSHAREDFILEFROMSHAREDFILE")
    monkeypatch.setenv("ST_NOTIFY_TOKEN_FILE", str(shared))

    assert SyncScheduler()._notifier is not None


async def test_notify_failure_never_propagates(monkeypatch: pytest.MonkeyPatch) -> None:
    """A dead Telegram must not take the sync run down with it."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "1111111111:TESTTESTTESTTESTTESTTESTTEST")
    s = SyncScheduler()

    async def boom(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("telegram down")

    monkeypatch.setattr(s._notifier, "send", boom)

    await s._notify("hello")  # must not raise


def test_importing_st_notify_installs_token_redaction() -> None:
    """Importing the package is what protects this service's logs."""
    from st_notify import RedactTokenFilter

    assert any(isinstance(f, RedactTokenFilter) for f in logging.getLogger("httpx").filters)
