from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

from plyer import notification


@dataclass(frozen=True)
class PriceAlert:
    product_name: str
    product_url: str
    current_price: Decimal
    target_price: Decimal


class NotificationDispatcher(ABC):
    @abstractmethod
    async def send_price_alert(self, alert: PriceAlert) -> None:
        raise NotImplementedError


class EmailNotificationDispatcher(NotificationDispatcher):
    async def send_price_alert(self, alert: PriceAlert) -> None:
        raise NotImplementedError("Email notification delivery is not configured.")


class DesktopNotificationDispatcher(NotificationDispatcher):
    async def send_price_alert(self, alert: PriceAlert) -> None:
        await asyncio.to_thread(
            notification.notify,
            title=f"Price drop: {alert.product_name}",
            message=f"Current price: {alert.current_price} | Target: {alert.target_price}",
            app_name="LootBezos",
        )


class CompositeNotificationDispatcher(NotificationDispatcher):
    def __init__(self, dispatchers: list[NotificationDispatcher]) -> None:
        self._dispatchers = dispatchers

    async def send_price_alert(self, alert: PriceAlert) -> None:
        await asyncio.gather(
            *(dispatcher.send_price_alert(alert) for dispatcher in self._dispatchers),
            return_exceptions=True,
        )
