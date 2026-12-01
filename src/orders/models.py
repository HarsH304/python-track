from decimal import Decimal
from enum import StrEnum
from typing import Any, Self

from pydantic import BaseModel, Field, field_validator, model_validator


class Side(StrEnum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(StrEnum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"


class Instrument(BaseModel):
    symbol: str
    tick_size: Decimal
    lot_size: int
    lower_band: Decimal
    upper_band: Decimal


class Order(BaseModel):
    symbol: str
    side: Side
    order_type: OrderType
    quantity: int = Field(gt=0)
    price: Decimal | None = None

    @field_validator("price", mode="before")
    @classmethod
    def no_float(cls, value: object) -> object:
        if isinstance(value, float):
            raise ValueError("price must be a string or Decimal, never a float")
        return value

    @model_validator(mode="after")
    def limit_needs_price(self) -> Self:
        if self.order_type is OrderType.LIMIT and self.price is None:
            raise ValueError("a LIMIT order needs a price")
        return self


def build_order(data: dict[str, Any], instrument: Instrument) -> Order:
    """Validate the raw order, then check it against the instrument's rules."""
    order = Order.model_validate(data)
    if order.quantity % instrument.lot_size != 0:
        raise ValueError(f"quantity {order.quantity} is not a multiple of lot size {instrument.lot_size}")
    if order.price is not None:
        if order.price % instrument.tick_size != 0:
            raise ValueError(f"price {order.price} is not a multiple of tick size {instrument.tick_size}")
        if not instrument.lower_band <= order.price <= instrument.upper_band:
            raise ValueError(
                f"price {order.price} is outside the band {instrument.lower_band} to {instrument.upper_band}"
            )
    return order
