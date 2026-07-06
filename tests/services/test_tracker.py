from decimal import Decimal

import pytest

from src.database.models import Product
from src.services.tracker import ProductTracker


class FakeRepository:
    def __init__(self) -> None:
        self.saved_prices = []

    async def get_products(self) -> list[Product]:
        return [
            Product(
                id=1,
                name="Example Product",
                url="https://example.com/product",
                target_price=Decimal("20.00"),
            )
        ]

    async def save_price(self, product_id: int, price: Decimal) -> None:
        self.saved_prices.append((product_id, price))


class FakeScraper:
    async def fetch(self, url: str) -> str:
        return """
        <html>
          <span id="productTitle">Example Product</span>
          <span class="a-price">
            <span class="a-offscreen">$19.99</span>
          </span>
        </html>
        """


class FakePriceService:
    def is_target_price_met(self, current_price: Decimal, product: Product) -> bool:
        return current_price <= product.target_price


@pytest.mark.asyncio
async def test_tracker_saves_price_and_sends_notification() -> None:
    repository = FakeRepository()
    notifications = []

    async def notify(product: Product, current_price: Decimal) -> None:
        notifications.append((product.id, current_price))

    tracker = ProductTracker(
        repository=repository,  # type: ignore[arg-type]
        scraper=FakeScraper(),  # type: ignore[arg-type]
        price_service=FakePriceService(),  # type: ignore[arg-type]
        notification_handler=notify,
    )

    await tracker.track_all_products()

    assert repository.saved_prices == [(1, Decimal("19.99"))]
    assert notifications == [(1, Decimal("19.99"))]
