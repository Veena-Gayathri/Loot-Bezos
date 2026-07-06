from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from src.database.repository import ProductRepository


@dataclass(frozen=True)
class DebugCycleSummary:
    products_processed: int
    records_written: int


class DebugCycleService:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    async def run_cycle(self) -> DebugCycleSummary:
        products = await self._repository.get_products()
        records_written = 0

        for product in products:
            await self._repository.save_price(
                product_id=product.id,
                price=self._simulate_price_fetch(),
            )
            records_written += 1

        return DebugCycleSummary(
            products_processed=len(products),
            records_written=records_written,
        )

    def _simulate_price_fetch(self) -> Decimal:
        return Decimal("99.99")
