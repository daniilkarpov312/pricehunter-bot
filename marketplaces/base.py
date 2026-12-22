from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ProductOffer:
    marketplace: str
    title: str
    price: int | None
    currency: str
    url: str
    seller: str | None = None
    product_id: str | None = None


class MarketplaceAdapter(ABC):
    name: str

    @abstractmethod
    async def search(self, query: str) -> list[ProductOffer]:
        """Return verified offers. Empty list means no verified results."""
        raise NotImplementedError

    @abstractmethod
    async def get_product(self, url: str) -> ProductOffer | None:
        """Return one verified offer from a product URL."""
        raise NotImplementedError
