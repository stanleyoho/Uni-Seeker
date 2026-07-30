"""Unit tests for FinMind symbol → data_id conversion.

Regression guard for the 2026-07-30 silent-sync incident: ``".TW"`` is a
*prefix* of ``".TWO"``, so ``"5511.TWO".replace(".TW", "")`` produced the
bogus data_id ``"5511O"``. FinMind answered every such request with
``record_count=0``, so all 1,134 TPEX symbols were unsyncable for months
while the scheduler kept reporting success.
"""

from __future__ import annotations

import pytest

from app.modules.finmind.symbols import to_finmind_id


@pytest.mark.parametrize(
    "symbol,expected",
    [
        # The incident case: OTC/TPEX symbols must NOT keep a trailing "O".
        ("5511.TWO", "5511"),
        ("6523.TWO", "6523"),
        ("00835B.TWO", "00835B"),
        ("709966.TWO", "709966"),
        # Listed/TWSE symbols keep working exactly as before.
        ("2330.TW", "2330"),
        ("0050.TW", "0050"),
        ("01004T.TW", "01004T"),
        ("5871A.TW", "5871A"),
        # Already-bare ids and non-TW symbols pass through untouched.
        ("2330", "2330"),
        ("AAPL", "AAPL"),
        ("", ""),
    ],
)
def test_to_finmind_id_strips_market_suffix(symbol: str, expected: str) -> None:
    assert to_finmind_id(symbol) == expected


def test_to_finmind_id_only_strips_a_trailing_suffix() -> None:
    """A suffix-looking substring in the middle is not a market suffix."""
    assert to_finmind_id("A.TWO.B") == "A.TWO.B"


def test_to_finmind_id_strips_at_most_one_suffix() -> None:
    """Guards against a naive chained ``.replace()`` re-introducing the bug."""
    assert to_finmind_id("2330.TW.TWO") == "2330.TW"


def test_to_finmind_id_trims_surrounding_whitespace() -> None:
    assert to_finmind_id("  2330.TWO  ") == "2330"


def test_to_bare_tw_code_is_an_alias_of_to_finmind_id() -> None:
    """The two names must never drift into two implementations again."""
    from app.services.market_data.symbols import to_bare_tw_code

    for symbol in ("5511.TWO", "2330.TW", "2330", "AAPL", "6488.two", "  0050.TW "):
        assert to_bare_tw_code(symbol) == to_finmind_id(symbol)


def test_to_finmind_id_is_case_insensitive_on_the_suffix() -> None:
    assert to_finmind_id("6488.two") == "6488"
    assert to_finmind_id("2330.tw") == "2330"
