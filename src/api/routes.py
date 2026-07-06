from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Protocol

from fastapi import APIRouter, Depends, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, HttpUrl

from src.api.dependencies import (
    get_debug_cycle_service,
    get_demo_product_service,
    get_product_service,
    get_tracking_service,
)
from src.services.debug_cycle import DebugCycleService
from src.services.demo_service import DemoProductService


router = APIRouter()
UI_INDEX_PATH = Path(__file__).resolve().parents[1] / "ui" / "index.html"


class ProductCreate(BaseModel):
    name: str
    url: HttpUrl
    target_price: Decimal


class ProductServiceProtocol(Protocol):
    async def list_products(self) -> list[dict[str, object]]: ...

    async def add_product(self, payload: ProductCreate) -> dict[str, object]: ...

    async def delete_product(self, product_id: int) -> None: ...

    async def get_price_history(self, product_id: int) -> list[dict[str, object]]: ...


class TrackingServiceProtocol(Protocol):
    async def track_all_products(self) -> None: ...


@router.get("/ui", response_class=HTMLResponse)
async def serve_ui() -> HTMLResponse:
    return HTMLResponse(UI_INDEX_PATH.read_text(encoding="utf-8"))


@router.get("/products/update-prices")
async def update_product_prices(
    demo_service: DemoProductService = Depends(get_demo_product_service),
) -> dict[str, object]:
    try:
        return await demo_service.update_prices()
    except Exception:
        return {
            "updated": [],
            "message": "Prices could not be updated",
            "timestamp": None,
            "status": "failed",
        }


@router.get("/products/summary")
async def get_products_summary(
    demo_service: DemoProductService = Depends(get_demo_product_service),
) -> dict[str, object]:
    try:
        return await demo_service.get_summary()
    except Exception:
        return {
            "total_products": 0,
            "products": [],
            "status": "failed",
        }


@router.get("/products")
async def get_products(
    product_service: ProductServiceProtocol = Depends(get_product_service),
) -> object:
    return await product_service.list_products()


@router.post("/products", status_code=status.HTTP_201_CREATED)
async def create_product(
    payload: ProductCreate,
    demo_service: DemoProductService = Depends(get_demo_product_service),
) -> object:
    try:
        return await demo_service.add_product_with_initial_price(payload)
    except Exception:
        return {
            "message": "Product could not be added",
            "product": None,
            "current_price": None,
            "status": "failed",
        }


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    product_service: ProductServiceProtocol = Depends(get_product_service),
) -> None:
    await product_service.delete_product(product_id)


@router.get("/history/{product_id}")
async def get_price_history(
    product_id: int,
    product_service: ProductServiceProtocol = Depends(get_product_service),
) -> object:
    return await product_service.get_price_history(product_id)


@router.post("/track", status_code=status.HTTP_202_ACCEPTED)
async def track_products(
    tracking_service: TrackingServiceProtocol = Depends(get_tracking_service),
) -> dict[str, str]:
    await tracking_service.track_all_products()
    return {"status": "accepted"}


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/system/status")
async def system_status() -> dict[str, str]:
    return {
        "api_status": "running",
        "db_status": "not_queried",
        "scheduler_status": "not_queried",
    }


@router.post("/debug/db-test")
async def debug_database_test(
    product_service: ProductServiceProtocol = Depends(get_product_service),
) -> dict[str, object]:
    product = await product_service.add_product(
        ProductCreate(
            name="Debug Product",
            url="https://example.com/debug-product",
            target_price=Decimal("1.00"),
        )
    )
    products = await product_service.list_products()
    saved_product = next(item for item in products if item["id"] == product["id"])

    return {
        "success": True,
        "record": saved_product,
    }


@router.post("/debug/run-cycle")
async def debug_run_cycle(
    service: DebugCycleService = Depends(get_debug_cycle_service),
) -> dict[str, int]:
    summary = await service.run_cycle()

    return {
        "products_processed": summary.products_processed,
        "records_written": summary.records_written,
    }
