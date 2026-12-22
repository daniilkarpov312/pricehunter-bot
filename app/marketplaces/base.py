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
    barcode: str | None = None
    seller: str | None = None
    fetched_at: datetime | None = None
    shipping_minor: int | None = None
    seller_rating: float | None = None
    in_stock: bool | None = None

    def __post_init__(self) -> None:
        if self.price_minor <= 0:
            raise ValueError("Offer price must be greater than zero")
        if self.shipping_minor is not None and self.shipping_minor < 0:
            raise ValueError("Shipping price cannot be negative")
        if self.seller_rating is not None and not 0 <= self.seller_rating <= 5:
            raise ValueError("Seller rating must be between 0 and 5")
        currency = self.currency.upper()
        if len(currency) != 3 or not currency.isascii() or not currency.isalpha():
            raise ValueError("Currency must be a three-letter code")
        object.__setattr__(self, "currency", currency)
        if not self.url.startswith(("https://", "http://")):
            raise ValueError("Offer URL must be absolute")


class MarketplaceAdapter(ABC):
    name: str

    @abstractmethod
    async def search(self, query: str) -> list[ProductOffer]:
        """Search only through an authorized data source."""

    @abstractmethod
    async def get_product(self, url: str) -> ProductOffer | None:
        """Fetch one offer only when its source is authorized and configured."""
