"""Dashboard business logic: KPIs, revenue trend and recent transactions.

Timezone strategy
-----------------
All date filters are UTC calendar dates. A range [start_date, end_date]
includes sales with start_date 00:00 UTC <= sale_date < (end_date + 1 day)
00:00 UTC. The previous period covers the same number of days and ends one
day before start_date.

Definitions
-----------
* Only sales with status "completed" count as orders. Cancelled, voided and
  other statuses are excluded from the KPIs and the revenue trend.
* Revenue = SUM(sales.total_amount) for completed sales. total_amount is
  treated as the net amount paid after discount.
* COGS = SUM(sales_items.quantity * sales_items.unit_cost) for the items of
  completed sales. unit_cost is the historical cost saved on each sale item
  when the sale was recorded. The current products.cost_price is never used.
* Cost data: a NULL unit_cost means the historical cost was missing when the
  sale was recorded. A recorded unit_cost of 0 is a valid, known zero cost.
  A completed sale has complete cost data when it has at least one item and
  no item has a NULL unit_cost. Sales with no item rows, or with any NULL
  item cost, count as missing cost data. Missing cost is never silently
  treated as zero: it is counted in orders_missing_cost_data and the API
  reports has_complete_cost_data = false. COGS adds only known item costs.
* Gross profit = Revenue - COGS.
* Gross profit margin (%) = Gross profit / Revenue * 100. It is null when
  Revenue is 0.
* Average order value = Revenue / completed orders. It is 0.00 when there
  are no completed orders.
* change_percent = (current - previous) / |previous| * 100. It is null when
  the previous value is missing or 0 (not enough comparison data).
"""

import uuid
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import Date, and_, case, cast, func, literal_column, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.customer import Customer
from app.models.sales import Sale, SaleItem
from app.schemas.dashboard import (
    CostDataInfo,
    DashboardOverviewResponse,
    DateRangeInfo,
    KpiCard,
    RecentTransaction,
    RecentTransactionsResponse,
    RevenueTrendPoint,
    RevenueTrendResponse,
)

UTC = timezone.utc
COMPLETED_STATUS = "completed"
DEFAULT_RANGE_DAYS = 30
MAX_RANGE_DAYS = 3660  # About 10 years.
CENT = Decimal("0.01")
HUNDRED = Decimal("100")

# Fixed SQL literal so PostgreSQL resolves timezone(text, timestamptz) without
# an untyped bind parameter.
UTC_LITERAL = literal_column("'UTC'")


@dataclass(frozen=True)
class DateRange:
    start_date: date
    end_date: date

    @property
    def days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    @property
    def start_dt(self) -> datetime:
        return datetime.combine(self.start_date, time.min, tzinfo=UTC)

    @property
    def end_dt_exclusive(self) -> datetime:
        return datetime.combine(self.end_date + timedelta(days=1), time.min, tzinfo=UTC)

    @property
    def previous(self) -> "DateRange":
        previous_end = self.start_date - timedelta(days=1)
        previous_start = previous_end - timedelta(days=self.days - 1)
        return DateRange(previous_start, previous_end)


@dataclass(frozen=True)
class PeriodMetrics:
    orders: int
    revenue: Decimal
    cogs: Decimal
    orders_with_cost: int

    @property
    def average_order_value(self) -> Decimal:
        if self.orders == 0:
            return Decimal("0")
        return self.revenue / Decimal(self.orders)

    @property
    def gross_profit(self) -> Decimal:
        return self.revenue - self.cogs

    @property
    def gross_profit_margin(self) -> Decimal | None:
        if self.revenue <= 0:
            return None
        return self.gross_profit / self.revenue * HUNDRED


def _round(value: Decimal) -> float:
    return float(value.quantize(CENT, rounding=ROUND_HALF_UP))


def _range_info(date_range: DateRange) -> DateRangeInfo:
    return DateRangeInfo(
        start_date=date_range.start_date,
        end_date=date_range.end_date,
        days=date_range.days,
    )


def resolve_date_range(
    start_date: date | None, end_date: date | None
) -> tuple[DateRange, DateRange]:
    """Validate the requested dates and return (current range, previous range)."""
    if start_date is None and end_date is None:
        end_date = datetime.now(UTC).date()
        start_date = end_date - timedelta(days=DEFAULT_RANGE_DAYS - 1)
    elif start_date is None or end_date is None:
        raise AppError("Provide both start_date and end_date, or neither.")

    if start_date > end_date:
        raise AppError("start_date must be on or before end_date.")

    days = (end_date - start_date).days + 1
    if days > MAX_RANGE_DAYS:
        raise AppError(f"Date range must be {MAX_RANGE_DAYS} days or fewer.")

    date_range = DateRange(start_date=start_date, end_date=end_date)
    return date_range, date_range.previous


def _build_kpi(current: Decimal | None, previous: Decimal | None) -> KpiCard:
    if current is None:
        return KpiCard(
            value=None,
            previous_value=_round(previous) if previous is not None else None,
            change_percent=None,
            comparison_available=False,
        )

    previous_value = _round(previous) if previous is not None else None
    comparison_available = previous is not None and previous != 0
    change_percent = None
    if comparison_available:
        change_percent = _round((current - previous) / abs(previous) * HUNDRED)

    return KpiCard(
        value=_round(current),
        previous_value=previous_value,
        change_percent=change_percent,
        comparison_available=comparison_available,
    )


def _period_metrics(
    db: Session, business_id: uuid.UUID, date_range: DateRange
) -> PeriodMetrics:
    """Aggregate completed sales for one business and one date range."""
    items_by_sale = (
        select(
            SaleItem.sale_id.label("sale_id"),
            func.count(SaleItem.sales_item_id).label("item_count"),
            func.coalesce(
                func.sum(case((SaleItem.unit_cost.is_(None), 1), else_=0)), 0
            ).label("missing_cost_items"),
            func.sum(SaleItem.quantity * SaleItem.unit_cost).label("cogs"),
        )
        .group_by(SaleItem.sale_id)
        .subquery()
    )
    has_complete_cost = and_(
        items_by_sale.c.item_count > 0,
        items_by_sale.c.missing_cost_items == 0,
    )
    row = db.execute(
        select(
            func.count(Sale.sale_id),
            func.coalesce(func.sum(Sale.total_amount), 0),
            func.coalesce(func.sum(items_by_sale.c.cogs), 0),
            func.coalesce(func.sum(case((has_complete_cost, 1), else_=0)), 0),
        )
        .select_from(Sale)
        .outerjoin(items_by_sale, items_by_sale.c.sale_id == Sale.sale_id)
        .where(
            Sale.business_id == business_id,
            Sale.status == COMPLETED_STATUS,
            Sale.sale_date >= date_range.start_dt,
            Sale.sale_date < date_range.end_dt_exclusive,
        )
    ).one()

    return PeriodMetrics(
        orders=int(row[0] or 0),
        revenue=Decimal(row[1] or 0),
        cogs=Decimal(row[2] or 0),
        orders_with_cost=int(row[3] or 0),
    )


def get_overview(
    db: Session,
    business_id: uuid.UUID,
    start_date: date | None,
    end_date: date | None,
) -> DashboardOverviewResponse:
    """Return KPI cards for the selected range and the previous period."""
    date_range, previous_range = resolve_date_range(start_date, end_date)
    current = _period_metrics(db, business_id, date_range)
    previous = _period_metrics(db, business_id, previous_range)

    return DashboardOverviewResponse(
        range=_range_info(date_range),
        previous_range=_range_info(previous_range),
        has_sales=current.orders > 0,
        total_revenue=_build_kpi(current.revenue, previous.revenue),
        total_orders=_build_kpi(Decimal(current.orders), Decimal(previous.orders)),
        average_order_value=_build_kpi(
            current.average_order_value, previous.average_order_value
        ),
        gross_profit=_build_kpi(current.gross_profit, previous.gross_profit),
        gross_profit_margin=_build_kpi(
            current.gross_profit_margin, previous.gross_profit_margin
        ),
        cost_data=CostDataInfo(
            orders_with_cost_data=current.orders_with_cost,
            orders_missing_cost_data=current.orders - current.orders_with_cost,
            has_complete_cost_data=current.orders_with_cost == current.orders,
        ),
    )


def _choose_granularity(days: int) -> str:
    if days <= 31:
        return "daily"
    if days <= 180:
        return "weekly"
    return "monthly"


def _bucket_starts(date_range: DateRange, granularity: str) -> list[date]:
    """Return every bucket start in the range, so gaps show as zero."""
    buckets: list[date] = []

    if granularity == "daily":
        day = date_range.start_date
        while day <= date_range.end_date:
            buckets.append(day)
            day += timedelta(days=1)
        return buckets

    if granularity == "weekly":
        day = date_range.start_date - timedelta(days=date_range.start_date.weekday())
        while day <= date_range.end_date:
            buckets.append(day)
            day += timedelta(days=7)
        return buckets

    day = date_range.start_date.replace(day=1)
    while day <= date_range.end_date:
        buckets.append(day)
        if day.month == 12:
            day = date(day.year + 1, 1, 1)
        else:
            day = date(day.year, day.month + 1, 1)
    return buckets


def get_revenue_trend(
    db: Session,
    business_id: uuid.UUID,
    start_date: date | None,
    end_date: date | None,
) -> RevenueTrendResponse:
    """Return revenue grouped by day, week or month, depending on range length."""
    date_range, _ = resolve_date_range(start_date, end_date)
    granularity = _choose_granularity(date_range.days)

    utc_sale_date = func.timezone(UTC_LITERAL, Sale.sale_date)
    if granularity == "daily":
        bucket = cast(utc_sale_date, Date)
    elif granularity == "weekly":
        bucket = cast(func.date_trunc("week", utc_sale_date), Date)
    else:
        bucket = cast(func.date_trunc("month", utc_sale_date), Date)

    rows = db.execute(
        select(
            bucket.label("bucket"),
            func.coalesce(func.sum(Sale.total_amount), 0).label("revenue"),
            func.count(Sale.sale_id).label("orders"),
        )
        .where(
            Sale.business_id == business_id,
            Sale.status == COMPLETED_STATUS,
            Sale.sale_date >= date_range.start_dt,
            Sale.sale_date < date_range.end_dt_exclusive,
        )
        .group_by(bucket)
        .order_by(bucket)
    ).all()

    totals: dict[date, tuple[Decimal, int]] = {
        row.bucket: (Decimal(row.revenue or 0), int(row.orders or 0)) for row in rows
    }

    points = []
    for start in _bucket_starts(date_range, granularity):
        revenue, orders = totals.get(start, (Decimal("0"), 0))
        points.append(
            RevenueTrendPoint(bucket_start=start, revenue=_round(revenue), orders=orders)
        )

    return RevenueTrendResponse(
        range=_range_info(date_range),
        granularity=granularity,
        points=points,
    )


def get_recent_transactions(
    db: Session,
    business_id: uuid.UUID,
    start_date: date | None,
    end_date: date | None,
    limit: int,
    offset: int,
) -> RecentTransactionsResponse:
    """Return transactions in the range, latest first, with pagination.

    All statuses are included so the order status column is meaningful.
    """
    date_range, _ = resolve_date_range(start_date, end_date)
    filters = (
        Sale.business_id == business_id,
        Sale.sale_date >= date_range.start_dt,
        Sale.sale_date < date_range.end_dt_exclusive,
    )

    total = db.scalar(select(func.count(Sale.sale_id)).where(*filters)) or 0

    rows = db.execute(
        select(
            Sale.sale_id,
            Sale.sale_date,
            Customer.customer_name,
            Sale.total_amount,
            Sale.status,
        )
        .select_from(Sale)
        .outerjoin(
            Customer,
            and_(
                Customer.customer_id == Sale.customer_id,
                Customer.business_id == Sale.business_id,
            ),
        )
        .where(*filters)
        .order_by(Sale.sale_date.desc(), Sale.sale_id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    items = [
        RecentTransaction(
            sale_id=row.sale_id,
            sale_date=row.sale_date.astimezone(UTC),
            customer_name=row.customer_name,
            total_amount=_round(Decimal(row.total_amount)),
            payment_status=None,
            status=row.status,
        )
        for row in rows
    ]

    return RecentTransactionsResponse(
        range=_range_info(date_range),
        items=items,
        total=int(total),
        limit=limit,
        offset=offset,
    )
