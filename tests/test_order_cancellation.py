from datetime import datetime, timedelta

import pytest
import orders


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