"""Pydantic response schemas for the dashboard module (Module 1)."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class DateRangeInfo(BaseModel):
    start_date: date = Field(description="First day in the range (UTC date, inclusive).")
    end_date: date = Field(description="Last day in the range (UTC date, inclusive).")
    days: int = Field(description="Number of calendar days in the range.")


class KpiCard(BaseModel):
    value: float | None = Field(
        default=None,
        description=(
            "Current value. Null only when the metric is undefined "
            "(gross profit margin with zero revenue)."
        ),
    )
    previous_value: float | None = Field(
        default=None,
        description="Value for the previous period of equal length, when it exists.",
    )
    change_percent: float | None = Field(
        default=None,
        description=(
            "Relative change from the previous period in percent. "
            "Null when no comparison data exists."
        ),
    )
    comparison_available: bool = Field(
        description="True when the previous period has enough data for a comparison."
    )


class CostDataInfo(BaseModel):
    orders_with_cost_data: int = Field(
        description=(
            "Completed orders with at least one item and no missing item cost. "
            "A recorded unit_cost of 0 counts as known cost."
        )
    )
    orders_missing_cost_data: int = Field(
        description=(
            "Completed orders with no item rows, or with any item that has a "
            "NULL unit_cost. Gross profit uses only known item costs."
        )
    )
    has_complete_cost_data: bool


class DashboardOverviewResponse(BaseModel):
    range: DateRangeInfo
    previous_range: DateRangeInfo
    timezone: str = "UTC"
    has_sales: bool
    total_revenue: KpiCard
    total_orders: KpiCard
    average_order_value: KpiCard
    gross_profit: KpiCard
    gross_profit_margin: KpiCard
    cost_data: CostDataInfo


class RevenueTrendPoint(BaseModel):
    bucket_start: date
    revenue: float
    orders: int


class RevenueTrendResponse(BaseModel):
    range: DateRangeInfo
    timezone: str = "UTC"
    granularity: Literal["daily", "weekly", "monthly"]
    points: list[RevenueTrendPoint]


class RecentTransaction(BaseModel):
    sale_id: UUID
    sale_date: datetime
    customer_name: str | None = None
    total_amount: float
    payment_status: str | None = Field(
        default=None,
        description="The sales table has no payment status column, so this is null.",
    )
    status: str


class RecentTransactionsResponse(BaseModel):
    range: DateRangeInfo
    timezone: str = "UTC"
    items: list[RecentTransaction]
    total: int
    limit: int
    offset: int
