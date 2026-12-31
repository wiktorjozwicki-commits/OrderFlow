from datetime import datetime, timedelta

import pytest
import orders
import storage


@pytest.mark.parametrize("status, seconds, expected", [
    ("NEW", 86400, True),
    ("PAID", 1200, True),
    ("PAID", 1800, True),
    ("PAID", 1801, False),
    ("PROCESSING", 600, True),
    ("PROCESSING", 900, True),
    ("PROCESSING", 901, False),
    ("SHIPPED", 60, False),
    ("DELIVERED", 60, False),
    ("CANCELLED", 60, False),
])
def test_can_cancel_order(monkeypatch, status, seconds, expected):
    current_time = datetime(2026, 12, 31, 12, 0, 0)

    monkeypatch.setattr(
        orders, "get_current_datetime", lambda: current_time
    )

    order = {
        "status": status,
        "created_at": (
            current_time - timedelta(seconds=seconds)
        ).isoformat()
    }

    assert orders.can_cancel_order(order) == expected

@pytest.fixture
def sample_orders(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIRECTORY", tmp_path)

    data = [
        {"id": "ORD-0001", "status": "NEW", "total": 120},
        {"id": "ORD-0002", "status": "SHIPPED", "total": 80},
        {"id": "ORD-0003", "status": "CANCELLED", "total": 50},
    ]

    orders.save_orders(data)
    return data


def test_cancel_success(sample_orders):
    assert orders.cancel_order("ORD-0001", True) is True

    sample_orders[0]["status"] = "CANCELLED"

    assert orders.load_orders() == sample_orders


def test_cancel_without_confirmation(sample_orders):
    assert orders.cancel_order("ORD-0001", False) is False
    assert orders.load_orders() == sample_orders


@pytest.mark.parametrize("order_id", [
    "ORD-0002",
    "ORD-0003",
    "ORD-9999"
])
def test_cancel_rejected(sample_orders, order_id):
    with pytest.raises(ValueError):
        orders.cancel_order(order_id, True)

    assert orders.load_orders() == sample_orders