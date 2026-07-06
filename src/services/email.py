from __future__ import annotations

import asyncio
import smtplib
from dataclasses import dataclass
from decimal import Decimal
from email.message import EmailMessage
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from src.database.models import Product


@dataclass(frozen=True)
class SMTPConfig:
    host: str
    port: int
    username: str
    password: str
    use_tls: bool
    from_address: str


@dataclass(frozen=True)
class ProductPriceAlertEmail:
    recipient: str
    product_name: str
    product_url: str
    current_price: Decimal
    target_price: Decimal


class EmailSender:
    def __init__(self, smtp_config: SMTPConfig, template_dir: str | Path) -> None:
        self._smtp_config = smtp_config
        self._templates = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(("html", "xml")),
        )

    def send_price_alert(self, alert: ProductPriceAlertEmail) -> None:
        message = EmailMessage()
        message["Subject"] = f"Price alert: {alert.product_name}"
        message["From"] = self._smtp_config.from_address
        message["To"] = alert.recipient
        message.set_content(
            f"{alert.product_name} is now {alert.current_price}. "
            f"Target price: {alert.target_price}. {alert.product_url}"
        )
        message.add_alternative(self._render_price_alert(alert), subtype="html")

        self._send(message)

    def _render_price_alert(self, alert: ProductPriceAlertEmail) -> str:
        template = self._templates.get_template("price_alert.html")
        return template.render(alert=alert)

    def _send(self, message: EmailMessage) -> None:
        with smtplib.SMTP(self._smtp_config.host, self._smtp_config.port) as server:
            if self._smtp_config.use_tls:
                server.starttls()

            server.login(self._smtp_config.username, self._smtp_config.password)
            server.send_message(message)


class EmailAlertService:
    def __init__(
        self,
        sender: EmailSender,
        recipient: str,
        enabled: bool,
    ) -> None:
        self._sender = sender
        self._recipient = recipient
        self._enabled = enabled

    async def send_price_alert_email(self, product: Product, current_price: Decimal) -> None:
        if not self._enabled:
            return

        alert = ProductPriceAlertEmail(
            recipient=self._recipient,
            product_name=product.name,
            product_url=product.url,
            current_price=current_price,
            target_price=product.target_price,
        )
        await asyncio.to_thread(self._sender.send_price_alert, alert)
