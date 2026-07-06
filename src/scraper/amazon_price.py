from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit, urlunsplit

import httpx
from bs4 import BeautifulSoup
from loguru import logger


PRICE_SELECTORS = (
    "span.a-price-whole",
    "span.a-offscreen",
    "#priceblock_ourprice",
    "#priceblock_dealprice",
)
PRICE_PATTERN = re.compile(r"₹\s?[0-9,]+(?:\.[0-9]{1,2})?")


@dataclass(frozen=True)
class AmazonPriceResult:
    price: Decimal | None
    stale: bool
    layer: str | None


def get_amazon_price(url: str) -> float | None:
    result = get_amazon_price_result(url)
    return float(result.price) if result.price is not None else None


def get_amazon_price_result(
    url: str,
    last_stored_price: Decimal | None = None,
    timeout_seconds: float = 15,
) -> AmazonPriceResult:
    try:
        normalized_url = _normalize_amazon_url(url)
        html = _fetch_html(normalized_url, timeout_seconds)
    except Exception:
        logger.exception("Amazon price scrape failed during HTTP fetch", url=url)
        return _database_fallback(url, last_stored_price)

    for layer_name, extractor in (
        ("css_selectors", _extract_price_from_selectors),
        ("regex", _extract_price_from_regex),
    ):
        try:
            price = extractor(html)
        except Exception:
            logger.exception("Amazon price scrape layer failed", url=url, layer=layer_name)
            continue

        if price is not None:
            logger.info("Amazon price scrape succeeded", url=url, layer=layer_name, price=str(price))
            return AmazonPriceResult(price=price, stale=False, layer=layer_name)

        logger.warning("Amazon price scrape layer returned no price", url=url, layer=layer_name)

    return _database_fallback(url, last_stored_price)


def _fetch_html(url: str, timeout_seconds: float) -> str:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9",
    }

    with httpx.Client(timeout=timeout_seconds, follow_redirects=True, headers=headers) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.text


def _normalize_amazon_url(url: str) -> str:
    parsed = urlsplit(url)
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))


def _extract_price_from_selectors(html: str) -> Decimal | None:
    soup = BeautifulSoup(html, "html.parser")

    for selector in PRICE_SELECTORS:
        element = soup.select_one(selector)
        if element is None:
            continue

        price = _normalize_price(element.get_text(" ", strip=True))
        if price is not None:
            logger.info("Amazon CSS selector matched", selector=selector, price=str(price))
            return price

    return None


def _extract_price_from_regex(html: str) -> Decimal | None:
    matches = PRICE_PATTERN.findall(html)
    prices = [price for price in (_normalize_price(match) for match in matches) if price is not None]

    if not prices:
        return None

    price = _select_highest_confidence_price(prices)
    logger.info("Amazon regex price matched", match_count=len(prices), price=str(price))
    return price


def _select_highest_confidence_price(prices: list[Decimal]) -> Decimal:
    plausible_prices = [price for price in prices if price >= Decimal("10")]
    if plausible_prices:
        return plausible_prices[0]

    return prices[0]


def _normalize_price(value: str) -> Decimal | None:
    normalized = value.replace("₹", "").replace(",", "").strip()
    normalized = "".join(character for character in normalized if character.isdigit() or character == ".")

    if not normalized:
        return None

    try:
        price = Decimal(normalized)
    except InvalidOperation:
        return None

    return price if price > 0 else None


def _database_fallback(url: str, last_stored_price: Decimal | None) -> AmazonPriceResult:
    if last_stored_price is None:
        logger.error("Amazon price scrape failed with no database fallback", url=url)
        return AmazonPriceResult(price=None, stale=False, layer=None)

    logger.warning(
        "Amazon price scrape using stale database fallback",
        url=url,
        price=str(last_stored_price),
        layer="database_fallback",
    )
    return AmazonPriceResult(price=last_stored_price, stale=True, layer="database_fallback")
