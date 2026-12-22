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


@dataclass(frozen=True, slots=True)
class CatalogProductGroup:
    identity: ProductIdentity
    title: str
    analyses: tuple[OfferAnalysisGroup, ...]


@dataclass(frozen=True, slots=True)
class CatalogAnalysis:
    products: tuple[CatalogProductGroup, ...]
    unverified_count: int
    unavailable_count: int


def _identity(offer: ProductOffer) -> ProductIdentity:
    return ProductIdentity(
        brand=offer.brand,
        model=offer.model,
        barcode=offer.barcode,
        title=offer.title,
    )


def _has_exact_identity(identity: ProductIdentity) -> bool:
    has_barcode = bool(identity.barcode and identity.barcode.isdigit())
    has_model = bool(identity.brand and identity.model)
    return has_barcode or has_model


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


def analyze_catalog_offers(offers: list[ProductOffer]) -> CatalogAnalysis:
    """Cluster search results only when their exact product identity is known.

    Offers with neither a numeric barcode nor a complete brand/model pair are
    deliberately left ungrouped; a similar title is not proof of identity.
    Every new offer must match every offer already in a cluster. This avoids
    transitive grouping where a missing barcode could bridge two conflicting
    known barcodes for otherwise identical model strings.
    """
    clusters: list[list[ProductOffer]] = []
    identities: list[ProductIdentity] = []
    unverified_count = 0

    for offer in offers:
        identity = _identity(offer)
        if not _has_exact_identity(identity):
            unverified_count += 1
            continue

        matching_index = next(
            (
                index
                for index, cluster in enumerate(clusters)
                if all(
                    same_product(identity, _identity(existing))
                    for existing in cluster
                )
            ),
            None,
        )
        if matching_index is None:
            identities.append(identity)
            clusters.append([offer])
        else:
            clusters[matching_index].append(offer)

    products: list[CatalogProductGroup] = []
    unavailable_count = 0
    for identity, cluster in zip(identities, clusters, strict=True):
        analysis = analyze_offers(cluster, identity)
        unavailable_count += analysis.unavailable_count
        if not analysis.groups:
            continue
        products.append(
            CatalogProductGroup(
                identity=identity,
                title=cluster[0].title,
                analyses=analysis.groups,
            )
        )

    # Product groups are different goods, so their prices are not comparable.
    # Keep the display order deterministic without ranking across currencies.
    products.sort(key=lambda product: product.title.casefold())
    return CatalogAnalysis(
        products=tuple(products),
        unverified_count=unverified_count,
        unavailable_count=unavailable_count,
    )
