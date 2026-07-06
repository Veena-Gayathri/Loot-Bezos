from decimal import Decimal

import pytest

from src.database.repository import ProductRepository


class FakeSession:
    def __init__(self) -> None:
        self.added = []
        self.committed = False
        self.refreshed = None

    def add(self, item: object) -> None:
        self.added.append(item)

    async def commit(self) -> None:
        self.committed = True

    async def refresh(self, item: object) -> None:
        self.refreshed = item


@pytest.mark.asyncio
async def test_add_product_persists_product() -> None:
    session = FakeSession()
    repository = ProductRepository(session)  # type: ignore[arg-type]

    product = await repository.add_product(
        name="Example Product",
        url="https://example.com/product",
        target_price=Decimal("99.99"),
    )

    assert product in session.added
    assert session.committed is True
    assert session.refreshed is product
