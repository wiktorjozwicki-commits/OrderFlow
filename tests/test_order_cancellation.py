from datetime import datetime, timedelta

import pytest
import orders
import storage
import main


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

@pytest.mark.parametrize("status, payment_method, expected", [
    ("NEW", "CARD", ""),
    ("NEW", "TRANSFER", ""),
    ("NEW", "CASH_ON_DELIVERY", ""),
    ("PAID", "CARD", "Wymagany ręczny zwrot środków."),
    ("PAID", "TRANSFER", "Wymagany ręczny zwrot środków."),
    ("PAID", "CASH_ON_DELIVERY", ""),
    ("PROCESSING", "CARD",
     "Sprawdź, czy klient zapłacił. Jeśli tak, wykonaj ręczny zwrot środków."),
    ("PROCESSING", "TRANSFER",
     "Sprawdź, czy klient zapłacił. Jeśli tak, wykonaj ręczny zwrot środków."),
    ("PROCESSING", "CASH_ON_DELIVERY", ""),
])
def test_refund_message(status, payment_method, expected):
    order = {
        "status": status,
        "payment_method": payment_method
    }

    assert orders.get_refund_message(order) == expected


@pytest.mark.parametrize("status, method, expected", [
    ("PAID", "CARD", "Wymagany ręczny zwrot środków."),
    ("PAID", "TRANSFER", "Wymagany ręczny zwrot środków."),
    ("PROCESSING", "CARD", "Sprawdź, czy klient zapłacił."),
    ("PROCESSING", "TRANSFER", "Sprawdź, czy klient zapłacił."),
    ("NEW", "CASH_ON_DELIVERY", None),
])
def test_display_refund_message(
    tmp_path, monkeypatch, capsys, status, method, expected
):
    monkeypatch.setattr(storage, "DATA_DIRECTORY", tmp_path)

    order = {
        "id": "ORD-0001",
        "status": status,
        "payment_method": method,
        "created_at": datetime.now().isoformat()
    }

    orders.save_orders([order])

    answers = iter(["ORD-0001", "TAK"])

    monkeypatch.setattr("builtins.input", lambda text: next(answers))

    main.handle_order_cancellation()

    output = capsys.readouterr().out

    assert "Anulowano zamówienie" in output

    if expected is not None:
        assert expected in output
    else:
        assert "zwrot" not in output.lower()


