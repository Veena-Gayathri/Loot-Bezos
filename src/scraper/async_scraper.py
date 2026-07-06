from __future__ import annotations

import asyncio
from itertools import cycle
from typing import Iterable

import httpx
from loguru import logger


DEFAULT_USER_AGENTS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36",
)


class AsyncScraper:
    def __init__(
        self,
        concurrency: int,
        timeout_seconds: float,
        retries: int,
        user_agents: Iterable[str] = DEFAULT_USER_AGENTS,
    ) -> None:
        self._semaphore = asyncio.Semaphore(concurrency)
        self._timeout = httpx.Timeout(timeout_seconds)
        self._retries = retries
        self._user_agents = cycle(user_agents)

    async def fetch(self, url: str) -> str:
        async with self._semaphore:
            logger.info("Scraper fetch started", url=url)
            async with httpx.AsyncClient(timeout=self._timeout, follow_redirects=True) as client:
                html = await self._fetch_with_retries(client, url)

            logger.info("Scraper fetch completed", url=url, response_bytes=len(html))
            return html

    async def fetch_many(self, urls: Iterable[str]) -> dict[str, str]:
        results = await asyncio.gather(
            *(self.fetch(url) for url in urls),
            return_exceptions=True,
        )

        return {
            url: result
            for url, result in zip(urls, results, strict=True)
            if isinstance(result, str)
        }

    async def _fetch_with_retries(self, client: httpx.AsyncClient, url: str) -> str:
        last_error: Exception | None = None

        for attempt in range(self._retries + 1):
            try:
                logger.info(
                    "Scraper request attempt started",
                    url=url,
                    attempt=attempt + 1,
                    max_attempts=self._retries + 1,
                )
                response = await client.get(url, headers=self._headers())
                response.raise_for_status()
                return response.text
            except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.TransportError) as error:
                last_error = error
                if attempt < self._retries:
                    logger.warning(
                        "Scraper request attempt failed; retrying",
                        url=url,
                        attempt=attempt + 1,
                        max_attempts=self._retries + 1,
                        error_type=type(error).__name__,
                    )
                    await asyncio.sleep(2**attempt)

        logger.error(
            "Scraper request failed after retries",
            url=url,
            max_attempts=self._retries + 1,
            error_type=type(last_error).__name__ if last_error is not None else None,
        )
        raise RuntimeError(f"Failed to fetch URL after retries: {url}") from last_error

    def _headers(self) -> dict[str, str]:
        return {
            "User-Agent": next(self._user_agents),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
