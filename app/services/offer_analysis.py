from __future__ import annotations

from dataclasses import dataclass

from app.marketplaces.base import ProductOffer
from app.services.product_matching import ProductIdentity, same_product


@dataclass(frozen=True, slots=True)
class OfferAnalysisGroup:
    currency: str
    offers: tuple[ProductOffer, ...]
    best_offer: ProductOffer
    comparison_basis: str


@dataclass(frozen=True, slots=True)
class OfferAnalysis:
    groups: tuple[OfferAnalysisGroup, ...]
    matched_count: int
    unavailable_count: int

    @property
    def eligible_count(self) -> int:
        return sum(len(group.offers) for group in self.groups)


def _identity(offer: ProductOffer) -> ProductIdentity:
    return ProductIdentity(
        brand=offer.brand,
        model=offer.model,
        barcode=offer.barcode,
        title=offer.title,
    )


def _rank_key(offer: ProductOffer, *, include_shipping: bool) -> tuple:
    comparable_price = offer.price_minor
    if include_shipping:
        comparable_price += offer.shipping_minor or 0
    rating_missing = offer.seller_rating is None
    rating = offer.seller_rating or 0.0
    return (
        comparable_price,
        rating_missing,
        -rating,
        offer.marketplace.casefold(),
        offer.title.casefold(),
    )


def analyze_offers(
    offers: list[ProductOffer], identity: ProductIdentity
) -> OfferAnalysis:
    """Filter exact product matches and rank offers without mixing currencies.

    Shipping-inclusive ranking is used only when shipping is known for every
    eligible offer in that currency. Otherwise offers are ranked by item price
    and the group explicitly reports that shipping is incomplete.
    """
    exact_matches = [
        offer for offer in offers if same_product(_identity(offer), identity)
    ]
    unavailable_count = sum(offer.in_stock is False for offer in exact_matches)
    eligible = [offer for offer in exact_matches if offer.in_stock is not False]

    by_currency: dict[str, list[ProductOffer]] = {}
    for offer in eligible:
        by_currency.setdefault(offer.currency, []).append(offer)

    groups: list[OfferAnalysisGroup] = []
    for currency, currency_offers in sorted(by_currency.items()):
        include_shipping = all(
            offer.shipping_minor is not None for offer in currency_offers
        )
        ranked = tuple(
            sorted(
                currency_offers,
                key=lambda offer: _rank_key(
                    offer, include_shipping=include_shipping
                ),
            )
        )
        groups.append(
            OfferAnalysisGroup(
                currency=currency,
                offers=ranked,
                best_offer=ranked[0],
                comparison_basis=(
                    "total_price"
                    if include_shipping
                    else "item_price_shipping_incomplete"
                ),
            )
        )

    return OfferAnalysis(
        groups=tuple(groups),
        matched_count=len(exact_matches),
        unavailable_count=unavailable_count,
    )
