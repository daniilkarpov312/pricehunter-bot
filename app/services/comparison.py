from __future__ import annotations

from app.marketplaces.base import ProductOffer
from app.services.offer_analysis import analyze_offers
from app.services.product_matching import ProductIdentity


def offers_for_same_product(
    offers: list[ProductOffer], identity: ProductIdentity
) -> list[ProductOffer]:
    """Return exact matches, grouped by currency and ranked by comparable price."""
    return [
        offer
        for group in analyze_offers(offers, identity).groups
        for offer in group.offers
    ]
