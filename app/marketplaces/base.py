from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class ProductOffer:
    marketplace: str
    title: str
    price_minor: int
    currency: str
    url: str
    product_id: str | None = None
    brand: str | None = None
    model: str | None = None
    seller: str | None = None
    fetched_at: datetime | None = None


class MarketplaceAdapter(ABC):
    name: str

    @abstractmethod
    async def search(self, query: str) -> list[ProductOffer]:
        """Search only through an authorized data source."""

    @abstractmethod
    async def get_product(self, url: str) -> ProductOffer | None:
        """Fetch one offer only when its source is authorized and configured."""
