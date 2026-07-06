from __future__ import annotations

import asyncio

import uvicorn

from src.api.app import create_app
from src.api.routes import router
from src.config.settings import load_settings
from src.core.logging_config import configure_logging


async def main() -> None:
    settings = load_settings()
    configure_logging(settings)

    app = create_app(settings=settings, routers=(router,))

    config = uvicorn.Config(
        app=app,
        host=settings.api.host,
        port=settings.api.port,
    )
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    asyncio.run(main())
