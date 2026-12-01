from decimal import Decimal
from typing import Self

from pydantic import BaseModel, Field, model_validator

from python_track.orders.enums import OrderType, Side


class Order(BaseModel):
    symbol: str
    side: Side
    order_type: OrderType
    quantity: int = Field(gt=0)
    price: Decimal | None = Field(default=None, strict=True)  # strict: only a Decimal, never a float

    @model_validator(mode="after")
    def limit_needs_price(self) -> Self:
        if self.order_type is OrderType.LIMIT and self.price is None:
            raise ValueError("a LIMIT order needs a price")
        return self
