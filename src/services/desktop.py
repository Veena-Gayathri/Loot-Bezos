from __future__ import annotations

import asyncio
from dataclasses import dataclass
from decimal import Decimal

from plyer import notification


@dataclass(frozen=True)
class DesktopPriceAlert:
    product_name: str
    current_price: Decimal
    target_price: Decimal


class DesktopNotifier:
    def __init__(self, app_name: str = "LootBezos") -> None:
        self._app_name = app_name

    async def send_price_drop(self, alert: DesktopPriceAlert) -> None:
        await asyncio.to_thread(
            notification.notify,
            title=f"Price drop: {alert.product_name}",
            message=f"Current price: {alert.current_price} | Target: {alert.target_price}",
            app_name=self._app_name,
        )
