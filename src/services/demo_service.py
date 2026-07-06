from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol

from loguru import logger
from pydantic import HttpUrl

from src.database.models import Product
from src.database.repository import ProductRepository
from src.scraper.amazon_price import get_amazon_price_result


class ProductCreatePayload(Protocol):
    name: str
    url: HttpUrl
    target_price: Decimal


class DemoProductService:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    async def add_product_with_initial_price(self, payload: ProductCreatePayload) -> dict[str, object]:
        product = await self._repository.add_product(
            name=payload.name,
            url=str(payload.url),
            target_price=payload.target_price,
        )
        price = await self._fetch_price(product)

        if price is not None:
            await self._repository.save_price(product.id, price)

        logger.info(
            "[DEMO] Product added + initial price fetched",
            product_id=product.id,
            current_price=str(price) if price is not None else None,
        )

        return {
            "message": "Product added",
            "product": self._serialize_product(product),
            "current_price": self._to_float(price),
        }

    async def update_prices(self) -> dict[str, object]:
        logger.info("[DEMO] Manual price update triggered")
        products = await self._repository.get_products()
        updated: list[dict[str, object]] = []

        for product in products:
            price = await self._fetch_price(product)
            if price is None:
                updated.append(
                    {
                        "name": product.name,
                        "current_price": None,
                        "status": "price_unavailable",
                    }
                )
                continue

            await self._repository.save_price(product.id, price)
            updated.append(
                {
                    "name": product.name,
                    "current_price": self._to_float(price),
                    "status": "updated",
                }
            )

        return {
            "updated": updated,
            "message": "Prices updated",
            "timestamp": datetime.now(UTC).isoformat(),
        }

    async def get_summary(self) -> dict[str, object]:
        products = await self._repository.get_products()
        product_summaries: list[dict[str, object]] = []

        for product in products:
            last_price = await self._repository.get_latest_price(product.id)
            product_summaries.append(
                {
                    "name": product.name,
                    "last_price": self._to_float(last_price),
                    "target_price": self._to_float(product.target_price),
                    "status": self._target_status(last_price, product.target_price),
                }
            )

        return {
            "total_products": len(products),
            "products": product_summaries,
        }

    async def _fetch_price(self, product: Product) -> Decimal | None:
        last_stored_price = await self._repository.get_latest_price(product.id)

        try:
            result = await asyncio.to_thread(
                get_amazon_price_result,
                product.url,
                last_stored_price,
            )
        except Exception:
            logger.exception("[DEMO] Price fetch failed", product_id=product.id)
            return None

        if result.price is None:
            logger.warning("[DEMO] Price fetch failed", product_id=product.id)
            return None

        logger.info(
            "[DEMO] Price fetch succeeded",
            product_id=product.id,
            price=str(result.price),
            stale=result.stale,
            layer=result.layer,
        )
        return result.price

    def _serialize_product(self, product: Product) -> dict[str, object]:
        return {
            "id": product.id,
            "name": product.name,
            "url": product.url,
            "target_price": self._to_float(product.target_price),
            "created_at": product.created_at.isoformat(),
        }

    def _target_status(self, last_price: Decimal | None, target_price: Decimal) -> str:
        if last_price is None:
            return "unknown"

        return "below_target" if last_price <= target_price else "above_target"

    def _to_float(self, value: Decimal | None) -> float | None:
        return float(value) if value is not None else None
