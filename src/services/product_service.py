from __future__ import annotations

from decimal import Decimal
from typing import Protocol

from pydantic import HttpUrl

from src.database.repository import ProductRepository


class ProductCreatePayload(Protocol):
    name: str
    url: HttpUrl
    target_price: Decimal


class ProductService:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    async def list_products(self) -> list[dict[str, object]]:
        products = await self._repository.get_products()
        return [self._serialize_product(product) for product in products]

    async def add_product(self, payload: ProductCreatePayload) -> dict[str, object]:
        product = await self._repository.add_product(
            name=payload.name,
            url=str(payload.url),
            target_price=payload.target_price,
        )
        return self._serialize_product(product)

    async def delete_product(self, product_id: int) -> None:
        await self._repository.delete_product(product_id)

    async def get_price_history(self, product_id: int) -> list[dict[str, object]]:
        history = await self._repository.get_price_history(product_id)
        return [
            {
                "id": record.id,
                "product_id": record.product_id,
                "price": str(record.price),
                "checked_at": record.checked_at.isoformat(),
            }
            for record in history
        ]

    def _serialize_product(self, product: object) -> dict[str, object]:
        return {
            "id": getattr(product, "id"),
            "name": getattr(product, "name"),
            "url": getattr(product, "url"),
            "target_price": str(getattr(product, "target_price")),
            "created_at": getattr(product, "created_at").isoformat(),
        }
