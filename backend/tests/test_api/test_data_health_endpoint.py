"""GET /api/v1/health/data — the "can I trust this data" endpoint.

Public and unauthenticated on purpose: it reports only aggregate row
counts and dates, and it is what a dashboard or an on-call human hits
first. Nothing in the payload identifies a user or exposes a price.
"""

from __future__ import annotations

from datetime import date, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import Market
from app.models.price import StockPrice
from app.models.stock import Stock


async def _stock_with_price(db: AsyncSession, symbol: str, day: date) -> None:
    s = Stock(symbol=symbol, name="Co", market=Market.TW_TWSE)
    db.add(s)
    await db.commit()
    await db.refresh(s)
    db.add(
        StockPrice(
            stock_id=s.id,
            date=day,
            open=10,
            high=11,
            low=9,
            close=10,
            volume=1,
            change=0,
            change_percent=0,
        )
    )
    await db.commit()


async def test_endpoint_is_reachable_without_auth(client: AsyncClient) -> None:
    r = await client.get("/api/v1/health/data")

    assert r.status_code == 200


async def test_payload_shape(client: AsyncClient, db_session: AsyncSession) -> None:
    await _stock_with_price(db_session, "2330.TW", date.today())

    body = (await client.get("/api/v1/health/data")).json()

    assert set(body) >= {"generated_at", "universe", "overall", "datasets"}
    prices = next(d for d in body["datasets"] if d["dataset"] == "prices")
    assert set(prices) >= {
        "dataset",
        "rows",
        "latest_date",
        "lag_days",
        "symbols_at_latest",
        "symbols_total",
        "coverage_pct",
        "median_lag_days",
        "verdict",
        "reason",
    }


async def test_partial_coverage_is_reported_as_degraded(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """The incident shape must surface through the API, not just the service."""
    today = date.today()
    await _stock_with_price(db_session, "2330.TW", today)
    for i in range(9):
        await _stock_with_price(db_session, f"11{i:02d}.TW", today - timedelta(days=90))

    body = (await client.get("/api/v1/health/data")).json()

    prices = next(d for d in body["datasets"] if d["dataset"] == "prices")
    assert prices["lag_days"] == 0
    assert prices["coverage_pct"] == 10.0
    assert prices["verdict"] == "degraded"


async def test_empty_database_reports_empty_not_error(client: AsyncClient) -> None:
    body = (await client.get("/api/v1/health/data")).json()

    assert body["overall"] == "empty"
    assert body["universe"] == 0
