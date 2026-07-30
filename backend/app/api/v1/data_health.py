"""Data-health endpoint — "is what I'm looking at trustworthy?".

Deliberately unauthenticated: the payload is aggregate row counts, dates
and coverage ratios, with no user data and no prices. It is the first
thing a dashboard or an on-call human hits, so gating it behind a login
would defeat the point.

See ``app.modules.data_health.service`` for why coverage rather than
freshness drives the verdicts.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.modules.data_health.service import Verdict, build_report

router = APIRouter(prefix="/health", tags=["health"])

DbSession = Annotated[AsyncSession, Depends(get_db)]


class DatasetHealthOut(BaseModel):
    dataset: str = Field(description="Sync-task name, e.g. 'prices'")
    table: str
    rows: int
    latest_date: date | None = Field(description="Newest date present in the table")
    lag_days: int | None = Field(
        description="Days between today and latest_date. Note this reflects the "
        "single most-current symbol — read it alongside coverage_pct."
    )
    symbols_at_latest: int = Field(description="Symbols holding a row on latest_date")
    symbols_with_any_data: int = Field(
        description="Symbols holding any row at all. median_lag_days is measured "
        "over these only — the rest have never been synced."
    )
    symbols_total: int = Field(description="Active stock universe")
    coverage_pct: float = Field(description="symbols_at_latest / symbols_total, percent")
    median_lag_days: int | None = Field(
        description="Half of symbols_with_any_data are at least this many days behind"
    )
    verdict: Verdict
    reason: str = Field(description="Human-readable explanation of the verdict")


class DataHealthOut(BaseModel):
    generated_at: datetime
    universe: int = Field(description="Active stocks the datasets are measured against")
    overall: Verdict = Field(description="Worst verdict across all datasets")
    datasets: list[DatasetHealthOut]


@router.get(
    "/data",
    response_model=DataHealthOut,
    summary="Per-dataset usability report",
)
async def get_data_health(db: DbSession) -> DataHealthOut:
    report = await build_report(db)
    return DataHealthOut(
        generated_at=report.generated_at,
        universe=report.universe,
        overall=report.overall,
        datasets=[DatasetHealthOut(**vars(d)) for d in report.datasets],
    )
