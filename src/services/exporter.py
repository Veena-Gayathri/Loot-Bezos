from __future__ import annotations

import csv
from pathlib import Path

from src.database.repository import ProductRepository


class PriceHistoryExporter:
    def __init__(self, repository: ProductRepository, export_folder: str | Path) -> None:
        self._repository = repository
        self._export_folder = Path(export_folder)

    async def export_price_history(self, product_id: int) -> Path:
        self._export_folder.mkdir(parents=True, exist_ok=True)
        history = await self._repository.get_price_history(product_id)
        export_path = self._export_folder / f"product_{product_id}_price_history.csv"

        with export_path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(("id", "product_id", "price", "checked_at"))

            for record in history:
                writer.writerow(
                    (
                        record.id,
                        record.product_id,
                        record.price,
                        record.checked_at.isoformat(),
                    )
                )

        return export_path
