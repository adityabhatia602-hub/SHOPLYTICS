"""Tests for the Module 1 dashboard API: KPIs, revenue trend, transactions."""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import select

from app.models.customer import Customer
from app.models.product import Product
from app.models.sales import Sale, SaleItem

DASHBOARD = "/api/v1/dashboard"


def _headers(data: dict) -> dict[str, str]:
    return {"Authorization": f"Bearer {data['access_token']}"}


def _business_id(data: dict) -> UUID:
    return UUID(data["user"]["business"]["business_id"])


def _utc_today() -> date:
    return datetime.now(timezone.utc).date()


def _day(offset: int) -> date:
    return _utc_today() + timedelta(days=offset)


def _at(day: date, hour: int = 12) -> datetime:
    return datetime.combine(day, time(hour=hour), tzinfo=timezone.utc)


def _params(start: date, end: date) -> dict[str, str]:
    return {"start_date": start.isoformat(), "end_date": end.isoformat()}


def _get_test_product(db_session, business_id: UUID) -> Product:
    product = db_session.scalar(
        select(Product).where(Product.business_id == business_id).limit(1)
    )
    if product is None:
        product = Product(
            business_id=business_id,
            product_name="Test product",
            selling_price=Decimal("500.00"),
            # Deliberately different from unit_cost, so tests prove that the
            # current product cost is never used for gross profit.
            cost_price=Decimal("999.00"),
        )
        db_session.add(product)
        db_session.flush()
    return product


# Sentinel: no item rows are added when unit_cost is not passed.
_NO_ITEM = object()


def _add_sale(
    db_session,
    business_id: UUID,
    *,
    sale_date: datetime,
    total_amount: str,
    status: str = "completed",
    customer: Customer | None = None,
    unit_cost: object = _NO_ITEM,
    quantity: int = 1,
) -> Sale:
    """Add a sale. Pass unit_cost="0.00" for a recorded zero cost, unit_cost=None
    for a NULL (missing) item cost, or leave unit_cost out for no item rows."""
    sale = Sale(
        business_id=business_id,
        customer_id=customer.customer_id if customer is not None else None,
        sale_date=sale_date,
        total_amount=Decimal(total_amount),
        status=status,
    )
    if unit_cost is not _NO_ITEM:
        product = _get_test_product(db_session, business_id)
        sale.items.append(
            SaleItem(
                product_id=product.product_id,
                quantity=quantity,
                unit_price=Decimal("100.00"),
                unit_cost=None if unit_cost is None else Decimal(unit_cost),
            )
        )
    db_session.add(sale)
    db_session.commit()
    return sale


def _add_customer(db_session, business_id: UUID, name: str) -> Customer:
    customer = Customer(business_id=business_id, customer_name=name)
    db_session.add(customer)
    db_session.commit()
    return customer


def _register_second_user(client) -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Neha Shah",
            "email": "neha@example.com",
            "password": "StrongPass123",
            "business_name": "Neha Boutique",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_overview_with_no_sales(client, registered_user):
    _, data = registered_user
    response = client.get(f"{DASHBOARD}/overview", headers=_headers(data))
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["has_sales"] is False
    assert body["timezone"] == "UTC"
    assert body["range"] == {
        "start_date": _day(-29).isoformat(),
        "end_date": _utc_today().isoformat(),
        "days": 30,
    }
    assert body["total_revenue"] == {
        "value": 0.0,
        "previous_value": 0.0,
        "change_percent": None,
        "comparison_available": False,
    }
    assert body["total_orders"]["value"] == 0.0
    assert body["total_orders"]["comparison_available"] is False
    assert body["average_order_value"]["value"] == 0.0
    assert body["gross_profit"]["value"] == 0.0
    assert body["gross_profit_margin"]["value"] is None
    assert body["gross_profit_margin"]["comparison_available"] is False
    assert body["cost_data"] == {
        "orders_with_cost_data": 0,
        "orders_missing_cost_data": 0,
        "has_complete_cost_data": True,
    }


def test_overview_with_completed_sales_excludes_cancelled_and_voided(
    client, db_session, registered_user
):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="1000.00", unit_cost="300.00", quantity=2,
    )
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="500.00", unit_cost="200.00",
    )
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="7777.00", status="cancelled", unit_cost="1.00",
    )
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="8888.00", status="voided", unit_cost="1.00",
    )

    response = client.get(
        f"{DASHBOARD}/overview", params=_params(today, today), headers=_headers(data)
    )
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["has_sales"] is True
    assert body["total_revenue"]["value"] == 1500.0
    assert body["total_orders"]["value"] == 2.0
    assert body["average_order_value"]["value"] == 750.0
    assert body["gross_profit"]["value"] == 700.0
    assert body["gross_profit_margin"]["value"] == 46.67
    assert body["cost_data"] == {
        "orders_with_cost_data": 2,
        "orders_missing_cost_data": 0,
        "has_complete_cost_data": True,
    }


def test_total_revenue_calculation(client, db_session, registered_user):
    _, data = registered_user
    business_id = _business_id(data)
    _add_sale(db_session, business_id, sale_date=_at(_day(-3)), total_amount="250.50")
    _add_sale(db_session, business_id, sale_date=_at(_day(-2)), total_amount="100.25")

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(_day(-6), _utc_today()),
        headers=_headers(data),
    ).json()
    assert body["total_revenue"]["value"] == 350.75


def test_total_orders_calculation(client, db_session, registered_user):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    for offset in (0, -1, -2):
        _add_sale(db_session, business_id, sale_date=_at(_day(offset)), total_amount="100.00")
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="100.00", status="cancelled",
    )

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(_day(-6), today),
        headers=_headers(data),
    ).json()
    assert body["total_orders"]["value"] == 3.0
    assert body["total_revenue"]["value"] == 300.0


def test_average_order_value_calculation(client, db_session, registered_user):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    for amount in ("100.00", "200.00", "300.00"):
        _add_sale(db_session, business_id, sale_date=_at(today), total_amount=amount)

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(today, today),
        headers=_headers(data),
    ).json()
    assert body["average_order_value"]["value"] == 200.0


def test_gross_profit_uses_historical_unit_cost(client, db_session, registered_user):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="1000.00", unit_cost="300.00", quantity=2,
    )

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(today, today),
        headers=_headers(data),
    ).json()
    # Revenue 1000.00 - (2 x 300.00) = 400.00. The product cost_price of 999.00
    # is ignored.
    assert body["gross_profit"]["value"] == 400.0


def test_gross_profit_margin_calculation(client, db_session, registered_user):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="1000.00", unit_cost="300.00", quantity=2,
    )

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(today, today),
        headers=_headers(data),
    ).json()
    # (1000.00 - 600.00) / 1000.00 * 100 = 40.00%.
    assert body["gross_profit_margin"]["value"] == 40.0


def test_gross_profit_flags_orders_missing_cost_data(
    client, db_session, registered_user
):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    _add_sale(db_session, business_id, sale_date=_at(today), total_amount="500.00")
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="400.00", unit_cost="100.00",
    )

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(today, today),
        headers=_headers(data),
    ).json()
    assert body["gross_profit"]["value"] == 800.0
    assert body["cost_data"] == {
        "orders_with_cost_data": 1,
        "orders_missing_cost_data": 1,
        "has_complete_cost_data": False,
    }


def test_gross_profit_with_recorded_zero_unit_cost(client, db_session, registered_user):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="500.00", unit_cost="0.00", quantity=2,
    )

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(today, today),
        headers=_headers(data),
    ).json()
    # Zero is a recorded cost, so COGS is 0 and the order has cost data.
    assert body["gross_profit"]["value"] == 500.0
    assert body["gross_profit_margin"]["value"] == 100.0
    assert body["cost_data"] == {
        "orders_with_cost_data": 1,
        "orders_missing_cost_data": 0,
        "has_complete_cost_data": True,
    }


def test_gross_profit_with_null_unit_cost_is_missing_cost(
    client, db_session, registered_user
):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="500.00", unit_cost=None, quantity=2,
    )

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(today, today),
        headers=_headers(data),
    ).json()
    # A NULL item cost is missing cost. Gross profit uses known cost only (0)
    # and the order is flagged as missing.
    assert body["gross_profit"]["value"] == 500.0
    assert body["gross_profit_margin"]["value"] == 100.0
    assert body["cost_data"] == {
        "orders_with_cost_data": 0,
        "orders_missing_cost_data": 1,
        "has_complete_cost_data": False,
    }


def test_gross_profit_sale_without_item_rows_is_missing_cost(
    client, db_session, registered_user
):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    _add_sale(db_session, business_id, sale_date=_at(today), total_amount="500.00")

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(today, today),
        headers=_headers(data),
    ).json()
    assert body["gross_profit"]["value"] == 500.0
    assert body["cost_data"] == {
        "orders_with_cost_data": 0,
        "orders_missing_cost_data": 1,
        "has_complete_cost_data": False,
    }


def test_gross_profit_mixed_cost_data(client, db_session, registered_user):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    # Complete positive cost: revenue 400.00, COGS 100.00.
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="400.00", unit_cost="100.00",
    )
    # Recorded zero cost: revenue 300.00, COGS 0.00, complete cost data.
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="300.00", unit_cost="0.00", quantity=3,
    )
    # NULL item cost: revenue 200.00, missing cost data.
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="200.00", unit_cost=None, quantity=2,
    )
    # No item rows: revenue 100.00, missing cost data.
    _add_sale(db_session, business_id, sale_date=_at(today), total_amount="100.00")

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(today, today),
        headers=_headers(data),
    ).json()
    assert body["total_revenue"]["value"] == 1000.0
    # COGS uses known item costs only: 100.00 + 0.00 = 100.00.
    assert body["gross_profit"]["value"] == 900.0
    assert body["gross_profit_margin"]["value"] == 90.0
    assert body["cost_data"] == {
        "orders_with_cost_data": 2,
        "orders_missing_cost_data": 2,
        "has_complete_cost_data": False,
    }


def test_date_filter_excludes_out_of_range_and_compares_previous_period(
    client, db_session, registered_user
):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    _add_sale(db_session, business_id, sale_date=_at(_day(-2)), total_amount="200.00")
    _add_sale(db_session, business_id, sale_date=_at(_day(-10)), total_amount="100.00")
    _add_sale(db_session, business_id, sale_date=_at(_day(-60)), total_amount="900.00")

    body = client.get(
        f"{DASHBOARD}/overview",
        params=_params(_day(-6), today),
        headers=_headers(data),
    ).json()

    assert body["range"] == {
        "start_date": _day(-6).isoformat(),
        "end_date": today.isoformat(),
        "days": 7,
    }
    assert body["previous_range"] == {
        "start_date": _day(-13).isoformat(),
        "end_date": _day(-7).isoformat(),
        "days": 7,
    }
    assert body["total_revenue"]["value"] == 200.0
    assert body["total_revenue"]["previous_value"] == 100.0
    assert body["total_revenue"]["comparison_available"] is True
    assert body["total_revenue"]["change_percent"] == 100.0
    assert body["total_orders"]["value"] == 1.0
    assert body["total_orders"]["previous_value"] == 1.0
    assert body["total_orders"]["change_percent"] == 0.0


@pytest.mark.parametrize(
    "params",
    [
        {"start_date": "2026-12-10", "end_date": "2026-12-01"},
        {"start_date": "2026-12-01"},
        {"end_date": "2026-12-01"},
    ],
)
def test_overview_rejects_invalid_date_ranges(client, registered_user, params):
    _, data = registered_user
    response = client.get(
        f"{DASHBOARD}/overview", params=params, headers=_headers(data)
    )
    assert response.status_code == 400
    assert response.json()["code"] == "bad_request"


def test_overview_rejects_malformed_dates(client, registered_user):
    _, data = registered_user
    response = client.get(
        f"{DASHBOARD}/overview",
        params={"start_date": "not-a-date", "end_date": _utc_today().isoformat()},
        headers=_headers(data),
    )
    assert response.status_code == 422


def test_utc_midnight_boundaries(client, db_session, registered_user):
    _, data = registered_user
    business_id = _business_id(data)
    day = date(2026, 3, 15)
    _add_sale(
        db_session, business_id,
        sale_date=datetime(2026, 3, 14, 23, 59, 59, tzinfo=timezone.utc),
        total_amount="11.00",
    )
    _add_sale(
        db_session, business_id,
        sale_date=datetime(2026, 3, 15, 0, 0, 0, tzinfo=timezone.utc),
        total_amount="20.00",
    )
    _add_sale(
        db_session, business_id,
        sale_date=datetime(2026, 3, 15, 23, 59, 59, tzinfo=timezone.utc),
        total_amount="30.00",
    )
    _add_sale(
        db_session, business_id,
        sale_date=datetime(2026, 3, 16, 0, 0, 0, tzinfo=timezone.utc),
        total_amount="44.00",
    )

    params = _params(day, day)
    overview = client.get(
        f"{DASHBOARD}/overview", params=params, headers=_headers(data)
    ).json()
    assert overview["total_revenue"]["value"] == 50.0
    assert overview["total_orders"]["value"] == 2.0

    trend = client.get(
        f"{DASHBOARD}/revenue-trend", params=params, headers=_headers(data)
    ).json()
    assert trend["granularity"] == "daily"
    assert trend["points"] == [
        {"bucket_start": "2026-03-15", "revenue": 50.0, "orders": 2}
    ]

    transactions = client.get(
        f"{DASHBOARD}/recent-transactions", params=params, headers=_headers(data)
    ).json()
    assert transactions["total"] == 2
    assert [item["total_amount"] for item in transactions["items"]] == [30.0, 20.0]
    for item in transactions["items"]:
        received = datetime.fromisoformat(item["sale_date"].replace("Z", "+00:00"))
        assert received.utcoffset() == timedelta(0)
        assert received.date() == day


def test_timezone_aware_sale_dates_are_converted_to_utc(
    client, db_session, registered_user
):
    _, data = registered_user
    business_id = _business_id(data)
    ist = timezone(timedelta(hours=5, minutes=30))
    # 2026-03-15 05:30 IST is exactly 2026-03-15 00:00 UTC.
    _add_sale(
        db_session, business_id,
        sale_date=datetime(2026, 3, 15, 5, 30, tzinfo=ist),
        total_amount="60.00",
    )
    # 2026-03-15 04:00 IST is 2026-03-14 22:30 UTC, so it is outside the day.
    _add_sale(
        db_session, business_id,
        sale_date=datetime(2026, 3, 15, 4, 0, tzinfo=ist),
        total_amount="70.00",
    )

    day = date(2026, 3, 15)
    params = _params(day, day)
    overview = client.get(
        f"{DASHBOARD}/overview", params=params, headers=_headers(data)
    ).json()
    assert overview["total_revenue"]["value"] == 60.0

    transactions = client.get(
        f"{DASHBOARD}/recent-transactions", params=params, headers=_headers(data)
    ).json()
    assert transactions["total"] == 1
    raw = transactions["items"][0]["sale_date"]
    received = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    assert received.utcoffset() == timedelta(0)
    assert received == datetime(2026, 3, 15, 0, 0, tzinfo=timezone.utc)
    assert transactions["timezone"] == "UTC"


def test_revenue_trend_daily_aggregation(client, db_session, registered_user):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    _add_sale(db_session, business_id, sale_date=_at(today, 9), total_amount="120.50")
    _add_sale(db_session, business_id, sale_date=_at(today, 18), total_amount="100.00")
    _add_sale(db_session, business_id, sale_date=_at(_day(-2)), total_amount="80.00")
    _add_sale(
        db_session, business_id,
        sale_date=_at(today), total_amount="999.00", status="cancelled",
    )

    response = client.get(
        f"{DASHBOARD}/revenue-trend",
        params=_params(_day(-6), today),
        headers=_headers(data),
    )
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["granularity"] == "daily"
    points = body["points"]
    assert len(points) == 7
    assert [point["bucket_start"] for point in points] == [
        _day(-6 + index).isoformat() for index in range(7)
    ]
    assert points[-1] == {
        "bucket_start": today.isoformat(),
        "revenue": 220.5,
        "orders": 2,
    }
    assert points[-3] == {
        "bucket_start": _day(-2).isoformat(),
        "revenue": 80.0,
        "orders": 1,
    }
    assert sum(point["revenue"] for point in points) == 300.5


def test_revenue_trend_switches_to_weekly_and_monthly(
    client, db_session, registered_user
):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    _add_sale(db_session, business_id, sale_date=_at(today), total_amount="150.00")
    _add_sale(db_session, business_id, sale_date=_at(_day(-40)), total_amount="350.00")

    weekly = client.get(
        f"{DASHBOARD}/revenue-trend",
        params=_params(_day(-89), today),
        headers=_headers(data),
    ).json()
    assert weekly["granularity"] == "weekly"
    assert all(
        date.fromisoformat(point["bucket_start"]).weekday() == 0
        for point in weekly["points"]
    )
    assert sum(point["revenue"] for point in weekly["points"]) == 500.0

    _add_sale(db_session, business_id, sale_date=_at(_day(-200)), total_amount="250.00")
    monthly = client.get(
        f"{DASHBOARD}/revenue-trend",
        params=_params(_day(-399), today),
        headers=_headers(data),
    ).json()
    assert monthly["granularity"] == "monthly"
    assert all(
        date.fromisoformat(point["bucket_start"]).day == 1
        for point in monthly["points"]
    )
    assert sum(point["revenue"] for point in monthly["points"]) == 750.0


def test_revenue_trend_empty_state(client, registered_user):
    _, data = registered_user
    today = _utc_today()
    response = client.get(
        f"{DASHBOARD}/revenue-trend",
        params=_params(_day(-6), today),
        headers=_headers(data),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["granularity"] == "daily"
    assert len(body["points"]) == 7
    assert all(
        point["revenue"] == 0.0 and point["orders"] == 0 for point in body["points"]
    )


def test_recent_transactions_latest_first_and_pagination(
    client, db_session, registered_user
):
    _, data = registered_user
    business_id = _business_id(data)
    today = _utc_today()
    customer = _add_customer(db_session, business_id, "Meera Nair")

    oldest = _add_sale(
        db_session, business_id,
        sale_date=_at(_day(-2)), total_amount="100.00", customer=customer,
    )
    middle = _add_sale(
        db_session, business_id,
        sale_date=_at(_day(-1)), total_amount="200.00", status="cancelled",
    )
    newest = _add_sale(
        db_session, business_id, sale_date=_at(today), total_amount="300.00"
    )

    params = {**_params(_day(-6), today), "limit": 2}
    response = client.get(
        f"{DASHBOARD}/recent-transactions", params=params, headers=_headers(data)
    )
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["total"] == 3
    assert body["limit"] == 2
    assert body["offset"] == 0
    assert [item["sale_id"] for item in body["items"]] == [
        str(newest.sale_id),
        str(middle.sale_id),
    ]
    assert body["items"][0]["customer_name"] is None
    assert body["items"][0]["total_amount"] == 300.0
    assert body["items"][0]["status"] == "completed"
    assert body["items"][0]["payment_status"] is None
    assert body["items"][1]["status"] == "cancelled"

    page_two = client.get(
        f"{DASHBOARD}/recent-transactions",
        params={**params, "offset": 2},
        headers=_headers(data),
    ).json()
    assert [item["sale_id"] for item in page_two["items"]] == [str(oldest.sale_id)]
    assert page_two["items"][0]["customer_name"] == "Meera Nair"
    assert page_two["items"][0]["total_amount"] == 100.0


def test_recent_transactions_empty_state(client, registered_user):
    _, data = registered_user
    response = client.get(
        f"{DASHBOARD}/recent-transactions",
        params=_params(_day(-6), _utc_today()),
        headers=_headers(data),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 0


def test_recent_transactions_validates_pagination(client, registered_user):
    _, data = registered_user
    for bad_limit in (0, 51):
        response = client.get(
            f"{DASHBOARD}/recent-transactions",
            params={"limit": bad_limit},
            headers=_headers(data),
        )
        assert response.status_code == 422
    response = client.get(
        f"{DASHBOARD}/recent-transactions",
        params={"offset": -1},
        headers=_headers(data),
    )
    assert response.status_code == 422


def test_dashboard_endpoints_require_authentication(client):
    for path in ("overview", "revenue-trend", "recent-transactions"):
        response = client.get(f"{DASHBOARD}/{path}")
        assert response.status_code == 401
        assert response.json()["code"] == "authentication_error"


def test_dashboard_data_is_isolated_per_business(
    client, db_session, registered_user
):
    _, first = registered_user
    second = _register_second_user(client)
    first_business = _business_id(first)
    second_business = _business_id(second)
    today = _utc_today()

    _add_sale(
        db_session, first_business,
        sale_date=_at(today), total_amount="1000.00", unit_cost="400.00",
    )
    _add_sale(
        db_session, second_business,
        sale_date=_at(today), total_amount="5000.00", unit_cost="1000.00",
    )

    params = _params(today, today)
    first_overview = client.get(
        f"{DASHBOARD}/overview", params=params, headers=_headers(first)
    ).json()
    second_overview = client.get(
        f"{DASHBOARD}/overview", params=params, headers=_headers(second)
    ).json()
    assert first_overview["total_revenue"]["value"] == 1000.0
    assert first_overview["total_orders"]["value"] == 1.0
    assert second_overview["total_revenue"]["value"] == 5000.0

    first_trend = client.get(
        f"{DASHBOARD}/revenue-trend", params=params, headers=_headers(first)
    ).json()
    assert sum(point["revenue"] for point in first_trend["points"]) == 1000.0

    first_transactions = client.get(
        f"{DASHBOARD}/recent-transactions", params=params, headers=_headers(first)
    ).json()
    assert first_transactions["total"] == 1
    assert first_transactions["items"][0]["total_amount"] == 1000.0
