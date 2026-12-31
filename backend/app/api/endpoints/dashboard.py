"""Dashboard endpoints: overview KPIs, revenue trend and recent transactions.

Every query is scoped to the business of the authenticated user through
get_current_business.
"""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_business
from app.database.connection import get_db
from app.models.business import Business
from app.schemas.dashboard import (
    DashboardOverviewResponse,
    RecentTransactionsResponse,
    RevenueTrendResponse,
)
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

START_DATE_QUERY = Query(
    default=None,
    description="First day of the range, inclusive (UTC date, YYYY-MM-DD).",
)
END_DATE_QUERY = Query(
    default=None,
    description="Last day of the range, inclusive (UTC date, YYYY-MM-DD).",
)


@router.get(
    "/overview",
    response_model=DashboardOverviewResponse,
    summary="Get KPI cards for a date range",
)
def overview(
    start_date: date | None = START_DATE_QUERY,
    end_date: date | None = END_DATE_QUERY,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> DashboardOverviewResponse:
    return dashboard_service.get_overview(db, business.business_id, start_date, end_date)


@router.get(
    "/revenue-trend",
    response_model=RevenueTrendResponse,
    summary="Get revenue over time for a date range",
)
def revenue_trend(
    start_date: date | None = START_DATE_QUERY,
    end_date: date | None = END_DATE_QUERY,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> RevenueTrendResponse:
    return dashboard_service.get_revenue_trend(
        db, business.business_id, start_date, end_date
    )


@router.get(
    "/recent-transactions",
    response_model=RecentTransactionsResponse,
    summary="Get recent transactions for a date range, latest first",
)
def recent_transactions(
    start_date: date | None = START_DATE_QUERY,
    end_date: date | None = END_DATE_QUERY,
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> RecentTransactionsResponse:
    return dashboard_service.get_recent_transactions(
        db, business.business_id, start_date, end_date, limit, offset
    )
