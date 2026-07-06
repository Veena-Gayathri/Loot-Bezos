from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from src.database.models import PriceHistory, Product
from src.database.repository import ProductRepository


class PriceService:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    def is_price_drop(self, current_price: Decimal, previous_price: Decimal) -> bool:
        return current_price < previous_price

    def is_target_price_met(self, current_price: Decimal, product: Product) -> bool:
        return current_price <= product.target_price

    def percentage_change(self, current_price: Decimal, previous_price: Decimal) -> Decimal:
        if previous_price == 0:
            return Decimal("0.00")

        change = ((current_price - previous_price) / previous_price) * Decimal("100")
        return change.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    async def find_lowest_price(self, product_id: int) -> Decimal | None:
        history = await self._repository.get_price_history(product_id)
        return self.lowest_price_from_history(history)

    def lowest_price_from_history(self, history: list[PriceHistory]) -> Decimal | None:
        if not history:
            return None

        return min(price_record.price for price_record in history)
