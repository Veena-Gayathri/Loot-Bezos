from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.database.models import Product
from src.database.repository import ProductRepository
from src.scraper.amazon_price import get_amazon_price_result
from src.services.email import EmailAlertService


@dataclass(frozen=True)
class PriceFetchResult:
    product_id: int
    price: Decimal | None
    stale: bool


@dataclass(frozen=True)
class ProductPriceRequest:
    product: Product
    last_stored_price: Decimal | None


class BackgroundPriceTracker:
    def __init__(
        self,
        session_maker: async_sessionmaker[AsyncSession],
        timeout_seconds: float,
        email_alert_service: EmailAlertService | None = None,
    ) -> None:
        self._session_maker = session_maker
        self._timeout_seconds = timeout_seconds
        self._email_alert_service = email_alert_service

    async def run_once(self) -> None:
        last_price_update_at: str | None = None

        async with self._session_maker() as session:
            repository = ProductRepository(session)
            products = await repository.get_products()
            logger.info("Background price tracking cycle started", products_tracked=len(products))
            price_requests = [
                ProductPriceRequest(
                    product=product,
                    last_stored_price=await repository.get_latest_price(product.id),
                )
                for product in products
            ]

            results = await asyncio.gather(
                *(self._fetch_product_price(request) for request in price_requests),
                return_exceptions=True,
            )

            records_written = 0
            fetch_failures = 0
            for result in results:
                if not isinstance(result, PriceFetchResult) or result.price is None:
                    fetch_failures += 1
                    continue

                await repository.save_price(
                    product_id=result.product_id,
                    price=result.price,
                )
                records_written += 1
                last_price_update_at = datetime.now(UTC).isoformat()

                product = next(item for item in products if item.id == result.product_id)
                if not result.stale and result.price <= product.target_price:
                    await self._send_price_alert(product, result.price)

        logger.info(
            "Background price tracking cycle completed",
            products_processed=len(products),
            records_written=records_written,
            fetch_failures=fetch_failures,
            last_price_update_at=last_price_update_at,
        )

    async def _fetch_product_price(
        self,
        price_request: ProductPriceRequest,
    ) -> PriceFetchResult:
        product = price_request.product
        try:
            result = await asyncio.to_thread(
                get_amazon_price_result,
                product.url,
                price_request.last_stored_price,
                self._timeout_seconds,
            )
        except Exception:
            logger.exception(
                "Failed to fetch product price",
                product_id=product.id,
                product_url=product.url,
            )
            return PriceFetchResult(product_id=product.id, price=None, stale=False)

        if result.price is None:
            logger.warning(
                "Product price not found in fetched page",
                product_id=product.id,
                product_url=product.url,
            )
        else:
            logger.info(
                "Product price fetched",
                product_id=product.id,
                price=str(result.price),
                scrape_layer=result.layer,
                stale=result.stale,
            )

        return PriceFetchResult(product_id=product.id, price=result.price, stale=result.stale)

    async def _send_price_alert(self, product: Product, current_price: Decimal) -> None:
        if self._email_alert_service is None:
            return

        try:
            await self._email_alert_service.send_price_alert_email(product, current_price)
            logger.info(
                "Price alert email sent",
                product_id=product.id,
                current_price=str(current_price),
                target_price=str(product.target_price),
            )
        except Exception:
            logger.exception(
                "Failed to send price alert email",
                product_id=product.id,
                current_price=str(current_price),
            )
