from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from bs4 import BeautifulSoup


@dataclass(frozen=True)
class ParsedProduct:
    title: str | None
    price: Decimal | None
    availability: str | None


def parse_product_page(html: str) -> ParsedProduct:
    soup = BeautifulSoup(html, "html.parser")

    return ParsedProduct(
        title=_extract_title(soup),
        price=_extract_price(soup),
        availability=_extract_availability(soup),
    )


def _extract_title(soup: BeautifulSoup) -> str | None:
    title = soup.select_one("#productTitle")
    if title is None:
        return None

    return title.get_text(strip=True) or None


def _extract_price(soup: BeautifulSoup) -> Decimal | None:
    selectors = (
        "#priceblock_ourprice",
        "#priceblock_dealprice",
        "#priceblock_saleprice",
        ".a-price .a-offscreen",
    )

    for selector in selectors:
        element = soup.select_one(selector)
        if element is None:
            continue

        price = _to_decimal(element.get_text(strip=True))
        if price is not None:
            return price

    return None


def _extract_availability(soup: BeautifulSoup) -> str | None:
    availability = soup.select_one("#availability")
    if availability is None:
        return None

    return availability.get_text(" ", strip=True) or None


def _to_decimal(value: str) -> Decimal | None:
    normalized = "".join(character for character in value if character.isdigit() or character == ".")
    if not normalized:
        return None

    try:
        return Decimal(normalized)
    except InvalidOperation:
        return None
