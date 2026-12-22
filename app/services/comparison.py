from __future__ import annotations

from app.marketplaces.base import ProductOffer
from app.services.product_matching import ProductIdentity, same_product


def offers_for_same_product(
    offers: list[ProductOffer], identity: ProductIdentity
) -> list[ProductOffer]:
    """Keep only offers with an exact barcode or exact brand+model identity."""
    matches = [
        offer
        for offer in offers
        if same_product(
            ProductIdentity(
                brand=offer.brand,
                model=offer.model,
                barcode=offer.barcode,
                title=offer.title,
            ),
            identity,
        )
    ]
    return sorted(matches, key=lambda offer: (offer.currency, offer.price_minor))
