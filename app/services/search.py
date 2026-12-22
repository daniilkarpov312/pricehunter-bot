from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

from app.marketplaces.base import ProductOffer
from app.marketplaces.registry import MarketplaceRegistry

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class SearchReport:
    offers: list[ProductOffer]
    configured_sources: list[str]
    failed_sources: dict[str, str]


class ProductSearchService:
    def __init__(self, registry: MarketplaceRegistry, timeout_seconds: float = 12.0) -> None:
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be greater than zero")
        self.registry = registry
        self.timeout_seconds = timeout_seconds

    async def search(self, query: str) -> SearchReport:
        query = query.strip()
        if not query:
            return SearchReport(offers=[], configured_sources=[], failed_sources={})

        active = [
            adapter
            for name in self.registry.available_names()
            if (adapter := self.registry.get(name)) is not None
        ]
        if not active:
            return SearchReport(offers=[], configured_sources=[], failed_sources={})

        async def run(adapter):
            try:
                offers = await asyncio.wait_for(
                    adapter.search(query), timeout=self.timeout_seconds
                )
                return adapter.name, offers, None
            except Exception as exc:
                logger.warning("Marketplace search failed: %s: %s", adapter.name, exc)
                return adapter.name, [], type(exc).__name__

        results = await asyncio.gather(*(run(adapter) for adapter in active))
        offers: list[ProductOffer] = []
        failures: dict[str, str] = {}
        for name, provider_offers, error in results:
            offers.extend(provider_offers)
            if error:
                failures[name] = error

        # Minor units are comparable only inside the same currency.
        offers.sort(
            key=lambda offer: (
                offer.currency,
                offer.price_minor,
                offer.marketplace,
                offer.title.casefold(),
            )
        )
        return SearchReport(
            offers=offers,
            configured_sources=[adapter.name for adapter in active],
            failed_sources=failures,
        )
