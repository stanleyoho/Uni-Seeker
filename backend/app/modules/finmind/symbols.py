"""Symbol helpers for the FinMind API.

Internally stocks carry Yahoo-style symbols (``2330.TW`` for TWSE,
``5511.TWO`` for TPEX/OTC). FinMind's ``data_id`` is the bare exchange
code with no suffix, so every call site has to strip it first.

Do that through :func:`to_finmind_id` and nowhere else. Hand-rolled
``symbol.replace(".TW", "")`` is silently wrong for OTC symbols — ``".TW"``
is a prefix of ``".TWO"``, so it yields ``"5511O"``, which FinMind answers
with ``record_count=0`` rather than an error. That is exactly how the whole
TPEX half of the universe went unsynced from 2026-04 to 2026-07 while the
scheduler kept reporting success.

This module is the single implementation of that conversion. It lives in
``app.modules`` rather than ``app.services`` so both layers can use it
without ``app.modules.*`` importing upward into ``app.services.*``;
``app.services.market_data.symbols.to_bare_tw_code`` is a thin alias kept
for its existing callers.
"""

from __future__ import annotations

# Longest suffix first: ".TW" is a prefix of ".TWO", so testing ".TW"
# first would truncate OTC symbols to a trailing "O".
_MARKET_SUFFIXES = (".TWO", ".TW")


def to_finmind_id(symbol: str) -> str:
    """Return the bare FinMind ``data_id`` for an internal *symbol*.

    Strips at most one trailing market suffix, case-insensitively. Symbols
    that carry no suffix (or a non-TW one) are returned unchanged apart
    from surrounding whitespace.

    >>> to_finmind_id("5511.TWO")
    '5511'
    >>> to_finmind_id("2330.TW")
    '2330'
    >>> to_finmind_id("AAPL")
    'AAPL'
    """
    cleaned = symbol.strip()
    upper = cleaned.upper()
    for suffix in _MARKET_SUFFIXES:
        if upper.endswith(suffix):
            return cleaned[: -len(suffix)]
    return cleaned
