from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.repository import ProductRepository
from src.database.session import get_session
from src.services.debug_cycle import DebugCycleService
from src.services.demo_service import DemoProductService
from src.services.product_service import ProductService
from src.services.tracking_service import TrackingService


def get_database_session(
    session: AsyncSession = Depends(get_session),
) -> AsyncSession:
    return session


def get_product_repository(
    session: AsyncSession = Depends(get_database_session),
) -> ProductRepository:
    return ProductRepository(session)


def get_product_service(
    repository: ProductRepository = Depends(get_product_repository),
) -> ProductService:
    return ProductService(repository)


def get_demo_product_service(
    repository: ProductRepository = Depends(get_product_repository),
) -> DemoProductService:
    return DemoProductService(repository)


def get_tracking_service() -> TrackingService:
    return TrackingService()


def get_debug_cycle_service(
    repository: ProductRepository = Depends(get_product_repository),
) -> DebugCycleService:
    return DebugCycleService(repository)
