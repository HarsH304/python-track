from decimal import Decimal

import pytest

from orders import Instrument, build_order

# Variant C
HRBK = Instrument(
    symbol="HRBK", tick_size=Decimal("0.05"), lot_size=1, lower_band=Decimal("50.00"), upper_band=Decimal("74.90")
)
NMBS = Instrument(
    symbol="NMBS26JULFUT",
    tick_size=Decimal("0.10"),
    lot_size=6400,
    lower_band=Decimal("105.60"),
    upper_band=Decimal("129.00"),
)


def limit(instrument: Instrument, quantity: str, price: object) -> dict[str, object]:
    return {"symbol": instrument.symbol, "side": "BUY", "order_type": "LIMIT", "quantity": quantity, "price": price}


@pytest.mark.parametrize(
    ("instrument", "quantity", "price"),
    [
        (HRBK, "10", "62.45"),
        (HRBK, "10", "50.00"),  # lower band edge
        (HRBK, "10", "74.90"),  # upper band edge
        (NMBS, "12800", "105.60"),  # lower band edge, 2 lots
        (NMBS, "6400", "129.00"),  # upper band edge, 1 lot
    ],
)
def test_valid_limit_order(instrument: Instrument, quantity: str, price: str) -> None:
    order = build_order(limit(instrument, quantity, price), instrument)
    assert isinstance(order.price, Decimal)
    assert str(order.price) == price  # exact, never rounded through float


@pytest.mark.parametrize("instrument", [HRBK, NMBS])
def test_market_order_needs_no_price(instrument: Instrument) -> None:
    data = {"symbol": instrument.symbol, "side": "SELL", "order_type": "MARKET", "quantity": str(instrument.lot_size)}
    assert build_order(data, instrument).price is None


@pytest.mark.parametrize(
    ("instrument", "quantity", "price"),
    [
        (HRBK, "10", "62.47"),  # tick: not a multiple of 0.05
        (NMBS, "6400", "117.35"),  # tick: not a multiple of 0.10
        (NMBS, "6401", "117.30"),  # lot: not a multiple of 6400
        (NMBS, "3200", "117.30"),  # lot: half a lot
        (HRBK, "0", "62.45"),  # lot: zero quantity
        (HRBK, "2.5", "62.45"),  # lot: not a whole number
        (HRBK, "10", "49.95"),  # band: one tick below
        (HRBK, "10", "74.95"),  # band: one tick above
        (NMBS, "6400", "105.50"),  # band: one tick below
        (NMBS, "6400", "129.10"),  # band: one tick above
        (HRBK, "10", None),  # LIMIT without a price
        (HRBK, "10", 62.45),  # price as a float
    ],
)
def test_invalid_order_is_rejected(instrument: Instrument, quantity: str, price: object) -> None:
    with pytest.raises(ValueError):
        build_order(limit(instrument, quantity, price), instrument)
