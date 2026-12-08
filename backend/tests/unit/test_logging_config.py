"""Third-party log-noise policy.

``httpx`` logs the full request URL at INFO and ``telegram`` echoes the
whole Bot API call — including the bot token — at DEBUG. With
``UNI_DEBUG=true`` that wrote the live token in cleartext into
``uni-seeker-backend.log`` on every notification, and the file rotates
through five 3 MB copies. These loggers stay at WARNING in every mode.
"""

from __future__ import annotations

import logging

import pytest

from app.logging_config import NOISY_LOGGERS, setup_logging


@pytest.mark.parametrize("debug", [True, False])
@pytest.mark.parametrize("name", sorted(NOISY_LOGGERS))
def test_noisy_third_party_loggers_stay_at_warning(name: str, debug: bool) -> None:
    setup_logging(debug=debug)

    assert logging.getLogger(name).level == logging.WARNING


def test_telegram_and_httpx_are_covered() -> None:
    """Pin the specific loggers that leaked the token."""
    assert {"httpx", "httpcore", "telegram"} <= NOISY_LOGGERS


@pytest.mark.parametrize("debug,expected", [(True, logging.DEBUG), (False, logging.INFO)])
def test_application_log_level_still_follows_debug(debug: bool, expected: int) -> None:
    setup_logging(debug=debug)

    assert logging.getLogger().level == expected
