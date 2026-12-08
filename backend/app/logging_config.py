import logging
import sys

import structlog

# Third-party loggers that print credentials or request bodies below WARNING.
#
# ``httpx`` logs "HTTP Request: POST https://api.telegram.org/bot<TOKEN>/..."
# at INFO, and python-telegram-bot echoes the full Bot API call at DEBUG.
# Under ``UNI_DEBUG=true`` that wrote the live bot token in cleartext to the
# rotating backend log on every notification. Pinned to WARNING in all modes:
# application logs still honour *debug*, these do not.
NOISY_LOGGERS = frozenset({"httpx", "httpcore", "telegram", "hpack", "urllib3"})


def setup_logging(debug: bool = False) -> None:
    """Configure structlog for structured JSON logging."""
    log_level = logging.DEBUG if debug else logging.INFO

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer() if debug else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Also configure stdlib logging to use structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )
    # basicConfig is a no-op once the root logger has handlers, so a second
    # call (tests, a reload) would silently keep the first level. Set it
    # explicitly to keep setup_logging idempotent.
    logging.getLogger().setLevel(log_level)

    for name in NOISY_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
