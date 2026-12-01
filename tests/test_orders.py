from decimal import Decimal

import pytest
from pydantic import ValidationError

from python_track.orders.enums import OrderType, Side
from python_track.orders.models import Order

# Instrument from my assigned variant
SYMBOL = "ALDR"
LOT_SIZE = 1
PRICE = Decimal("760.20")


def test_valid_limit_order() -> None:
    order = Order(symbol=SYMBOL, side=Side.BUY, order_type=OrderType.LIMIT, quantity=LOT_SIZE, price=PRICE)
    assert order.price == PRICE


def test_limit_order_without_price_is_invalid() -> None:
    with pytest.raises(ValidationError):
        Order(symbol=SYMBOL, side=Side.BUY, order_type=OrderType.LIMIT, quantity=LOT_SIZE)


def test_float_price_is_invalid() -> None:
    with pytest.raises(ValidationError):
        Order.model_validate(
            {"symbol": SYMBOL, "side": "BUY", "order_type": "LIMIT", "quantity": LOT_SIZE, "price": 760.20}
        )
