from __future__ import annotations

from app.marketplaces.base import MarketplaceAdapter


class MarketplaceRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, MarketplaceAdapter] = {}

    def register(self, adapter: MarketplaceAdapter) -> None:
        self._adapters[adapter.name] = adapter

    def available_names(self) -> list[str]:
        return sorted(self._adapters)

    def get(self, name: str) -> MarketplaceAdapter | None:
        return self._adapters.get(name)


registry = MarketplaceRegistry()
