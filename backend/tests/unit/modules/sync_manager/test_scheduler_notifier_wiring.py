"""Sync notifications route through the shared st-notify package.

Uni-Seeker used to keep its own ``TelegramNotifier`` pointed at a private
DM, which meant the ST-Channel chat_id lived in two places and this
service was the only one not covered by st_notify's token redaction.
Notifications now go to the ``uni-seeker`` forum topic like every other
project's.
"""

from __future__ import annotations

import logging

import pytest
from st_notify import TOPICS, AsyncNotifier

from app.modules.sync_manager.scheduler import UNI_SEEKER_TOPIC, SyncScheduler


def test_topic_constant_is_registered_in_the_shared_map() -> None:
    """Guard against a typo silently falling back to the General topic."""
    assert UNI_SEEKER_TOPIC in TOPICS


def test_notifier_is_the_shared_async_notifier(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import settings

    monkeypatch.setattr(settings, "telegram_bot_token", "1111111111:TESTTESTTESTTESTTESTTESTTEST")

    s = SyncScheduler()

    assert isinstance(s._notifier, AsyncNotifier)


def test_no_notifier_without_a_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """Token-less runs stay notification-free rather than erroring."""
    from app.config import settings

    monkeypatch.setattr(settings, "telegram_bot_token", "")

    assert SyncScheduler()._notifier is None


def test_chat_id_setting_is_no_longer_required(monkeypatch: pytest.MonkeyPatch) -> None:
    """st_notify owns the chat_id; an unset local setting must not disable notifications."""
    from app.config import settings

    monkeypatch.setattr(settings, "telegram_bot_token", "1111111111:TESTTESTTESTTESTTESTTESTTEST")
    monkeypatch.setattr(settings, "telegram_chat_id", "")

    assert SyncScheduler()._notifier is not None


async def test_notify_failure_never_propagates(monkeypatch: pytest.MonkeyPatch) -> None:
    """A dead Telegram must not take the sync run down with it."""
    from app.config import settings

    monkeypatch.setattr(settings, "telegram_bot_token", "1111111111:TESTTESTTESTTESTTESTTESTTEST")
    s = SyncScheduler()

    async def boom(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("telegram down")

    monkeypatch.setattr(s._notifier, "send", boom)

    await s._notify("hello")  # must not raise


def test_importing_st_notify_installs_token_redaction() -> None:
    """Importing the package is what protects this service's logs."""
    from st_notify import RedactTokenFilter

    assert any(isinstance(f, RedactTokenFilter) for f in logging.getLogger("httpx").filters)
