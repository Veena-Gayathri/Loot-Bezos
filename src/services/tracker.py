from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from decimal import Decimal

from loguru import logger

from src.database.models import Product
from src.database.repository import ProductRepository
from src.scraper.async_scraper import AsyncScraper
from src.scraper.parser import parse_product_page
from src.services.price_service import PriceService


NotificationHandler = Callable[[Product, Decimal], Awaitable[None]]


class ProductTracker:
    def __init__(
        self,
        repository: ProductRepository,
        scraper: AsyncScraper,
        price_service: PriceService,
        notification_handler: NotificationHandler | None = None,
    ) -> None:
        self._repository = repository
        self._scraper = scraper
        self._price_service = price_service
        self._notification_handler = notification_handler

    async def track_all_products(self) -> None:
        logger.info("Loading tracked products")
        products = await self._repository.get_products()

        if not products:
            logger.info("No tracked products found")
            return

        logger.info("Starting batch price tracking", product_count=len(products))
        await asyncio.gather(
            *(self.track_product(product) for product in products),
            return_exceptions=True,
        )
        logger.info("Finished batch price tracking", product_count=len(products))

    async def track_product(self, product: Product) -> None:
        logger.info("Tracking product", product_id=product.id, product_name=product.name)

        try:
            html = await self._scraper.fetch(product.url)
            parsed_product = parse_product_page(html)

            if parsed_product.price is None:
                logger.warning("Price not found", product_id=product.id, product_url=product.url)
                return

            await self._repository.save_price(product.id, parsed_product.price)
            logger.info(
                "Saved product price",
                product_id=product.id,
                price=str(parsed_product.price),
            )

            if self._price_service.is_target_price_met(parsed_product.price, product):
                logger.info(
                    "Target price reached",
                    product_id=product.id,
                    price=str(parsed_product.price),
                    target_price=str(product.target_price),
                )
                await self._send_notification(product, parsed_product.price)

        except Exception:
            logger.exception("Failed to track product", product_id=product.id, product_url=product.url)

    async def _send_notification(self, product: Product, current_price: Decimal) -> None:
        if self._notification_handler is None:
            logger.info("Notification skipped; no handler configured", product_id=product.id)
            return

        try:
            await self._notification_handler(product, current_price)
            logger.info("Notification sent", product_id=product.id)
        except Exception:
            logger.exception("Failed to send notification", product_id=product.id)
