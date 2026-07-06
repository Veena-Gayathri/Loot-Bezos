from __future__ import annotations

from decimal import Decimal

from loguru import logger
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import PriceHistory, Product


class ProductRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_product(
        self,
        name: str,
        url: str,
        target_price: Decimal,
    ) -> Product:
        product = Product(
            name=name,
            url=url,
            target_price=target_price,
        )
        try:
            self._session.add(product)
            await self._session.commit()
            await self._session.refresh(product)
            logger.info("Product created", product_id=product.id, product_name=product.name)
            return product
        except Exception:
            await self._session.rollback()
            logger.exception("Failed to create product", product_name=name, product_url=url)
            raise

    async def get_products(self) -> list[Product]:
        result = await self._session.execute(select(Product).order_by(Product.created_at))
        products = list(result.scalars().all())
        logger.info("Products read", count=len(products))
        return products

    async def save_price(
        self,
        product_id: int,
        price: Decimal,
    ) -> PriceHistory:
        price_history = PriceHistory(
            product_id=product_id,
            price=price,
        )
        try:
            self._session.add(price_history)
            await self._session.commit()
            await self._session.refresh(price_history)
            logger.info(
                "Price history record created",
                product_id=price_history.product_id,
                price_history_id=price_history.id,
                price=str(price_history.price),
            )
            return price_history
        except Exception:
            await self._session.rollback()
            logger.exception("Failed to create price history record", product_id=product_id)
            raise

    async def get_price_history(self, product_id: int) -> list[PriceHistory]:
        result = await self._session.execute(
            select(PriceHistory)
            .where(PriceHistory.product_id == product_id)
            .order_by(PriceHistory.checked_at)
        )
        history = list(result.scalars().all())
        logger.info("Price history read", product_id=product_id, count=len(history))
        return history

    async def get_latest_price(self, product_id: int) -> Decimal | None:
        result = await self._session.execute(
            select(PriceHistory.price)
            .where(PriceHistory.product_id == product_id)
            .order_by(PriceHistory.checked_at.desc())
            .limit(1)
        )
        latest_price = result.scalar_one_or_none()
        logger.info(
            "Latest price read",
            product_id=product_id,
            has_price=latest_price is not None,
        )
        return latest_price

    async def delete_product(self, product_id: int) -> None:
        try:
            await self._session.execute(delete(Product).where(Product.id == product_id))
            await self._session.commit()
            logger.info("Product deleted", product_id=product_id)
        except Exception:
            await self._session.rollback()
            logger.exception("Failed to delete product", product_id=product_id)
            raise
