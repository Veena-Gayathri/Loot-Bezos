from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from rich.console import Console
from rich.panel import Panel
from rich.table import Table


@dataclass(frozen=True)
class ProductDashboardItem:
    id: int
    name: str
    target_price: Decimal
    latest_price: Decimal | None
    status: str


@dataclass(frozen=True)
class SchedulerState:
    running: bool
    interval_seconds: int
    next_run: str | None


class Dashboard:
    def __init__(self, console: Console | None = None) -> None:
        self._console = console or Console()

    def render(
        self,
        products: list[ProductDashboardItem],
        scheduler_state: SchedulerState,
    ) -> None:
        self._console.clear()
        self._console.print(Panel.fit("LootBezos", style="bold cyan"))
        self._console.print(self._build_scheduler_table(scheduler_state))
        self._console.print(self._build_products_table(products))

    def _build_scheduler_table(self, scheduler_state: SchedulerState) -> Table:
        table = Table(title="Scheduler")
        table.add_column("State")
        table.add_column("Interval")
        table.add_column("Next Run")

        table.add_row(
            "running" if scheduler_state.running else "stopped",
            f"{scheduler_state.interval_seconds}s",
            scheduler_state.next_run or "-",
        )
        return table

    def _build_products_table(self, products: list[ProductDashboardItem]) -> Table:
        table = Table(title="Products")
        table.add_column("ID", justify="right")
        table.add_column("Name")
        table.add_column("Target Price", justify="right")
        table.add_column("Latest Price", justify="right")
        table.add_column("Status")

        for product in products:
            table.add_row(
                str(product.id),
                product.name,
                str(product.target_price),
                str(product.latest_price) if product.latest_price is not None else "-",
                product.status,
            )

        return table
