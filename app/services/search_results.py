from __future__ import annotations

from html import escape
from urllib.parse import quote_plus

from app.marketplaces.base import ProductOffer
from app.services.offer_analysis import CatalogAnalysis, analyze_catalog_offers
from app.services.search import SearchReport
from app.services.url_parser import detect_marketplace, normalize_url

CURRENCY_SYMBOLS = {"RUB": "₽", "USD": "$", "EUR": "€"}
EXPECTED_MARKETPLACES = {
    "wildberries": "Wildberries",
    "wb": "Wildberries",
    "ozon": "Ozon",
    "yandex": "Яндекс Маркет",
    "yandex market": "Яндекс Маркет",
    "яндекс маркет": "Яндекс Маркет",
}
MARKETPLACE_SEARCH_URLS = (
    ("Wildberries", "https://www.wildberries.ru/catalog/0/search.aspx?search="),
    ("Ozon", "https://www.ozon.ru/search/?text="),
    ("Яндекс Маркет", "https://market.yandex.ru/search?text="),
)
MAX_PRODUCTS_SHOWN = 3
MAX_OFFERS_PER_PRODUCT = 3
MAX_TITLE_LENGTH = 100
MAX_SELLER_LENGTH = 60


def _short(value: str, limit: int) -> str:
    value = value.strip()
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"


def format_minor_price(amount: int, currency: str) -> str:
    """Format integer minor currency units without losing precision."""
    whole, fraction = divmod(amount, 100)
    formatted_whole = f"{whole:,}".replace(",", " ")
    symbol = CURRENCY_SYMBOLS.get(currency, currency)
    return f"{formatted_whole},{fraction:02d} {symbol}"


def _marketplace_search_links(query: str) -> str:
    encoded_query = quote_plus(query)
    return "\n".join(
        f'<a href="{escape(base_url + encoded_query, quote=True)}">'
        f"{escape(name)}</a>"
        for name, base_url in MARKETPLACE_SEARCH_URLS
    )


def _safe_product_link(offer: ProductOffer) -> str:
    normalized = normalize_url(offer.url)
    if not normalized or not normalized.startswith("https://"):
        return "Ссылка не прошла проверку домена."
    detected = detect_marketplace(normalized)
    expected = EXPECTED_MARKETPLACES.get(offer.marketplace.casefold())
    if not detected or detected != expected:
        return "Ссылка не прошла проверку домена."
    if len(normalized) > 1000:
        return "Ссылка слишком длинная для безопасного отображения."
    return f'<a href="{escape(normalized, quote=True)}">Открыть товар</a>'


def _offer_line(offer: ProductOffer, position: int) -> str:
    parts = [
        f"{position}. <b>{escape(_short(offer.marketplace, 40))}</b> — "
        f"{format_minor_price(offer.price_minor, offer.currency)}"
    ]
    if offer.shipping_minor is not None:
        parts.append(
            f"доставка {format_minor_price(offer.shipping_minor, offer.currency)}"
        )
    if offer.seller:
        parts.append(f"продавец: {escape(_short(offer.seller, MAX_SELLER_LENGTH))}")
    if offer.seller_rating is not None:
        parts.append(f"рейтинг: {offer.seller_rating:.1f}/5")
    details = " · ".join(parts[1:])
    return f"{parts[0]}\n{details}\n{_safe_product_link(offer)}"


def _format_analysis(analysis: CatalogAnalysis) -> str:
    if not analysis.products:
        if analysis.unavailable_count:
            return (
                "Точные совпадения найдены, но все эти предложения отмечены "
                "источниками как отсутствующие в наличии."
            )
        return (
            "Нашёл предложения, но источники не передали достаточно точных "
            "идентификаторов товара (штрихкод или бренд и модель). "
            "Не буду выдавать похожие товары за одинаковые."
        )

    sections = ["<b>Результаты анализа предложений</b>"]
    for product_index, product in enumerate(
        analysis.products[:MAX_PRODUCTS_SHOWN], start=1
    ):
        title = escape(_short(product.title, MAX_TITLE_LENGTH))
        sections.append(f"\n<b>{product_index}. {title}</b>")
        for currency_group in product.analyses:
            basis = (
                "цена товара + доставка"
                if currency_group.comparison_basis == "total_price"
                else "цена товара; стоимость доставки известна не для всех"
            )
            sections.append(f"Валюта: {currency_group.currency}. Сравнение: {basis}.")
            best = currency_group.best_offer
            best_name = escape(_short(best.marketplace, 40))
            item_price = format_minor_price(best.price_minor, currency_group.currency)
            if currency_group.comparison_basis == "total_price":
                shipping = best.shipping_minor or 0
                total_price = format_minor_price(
                    best.price_minor + shipping, currency_group.currency
                )
                sections.append(
                    f"🏆 Лучшая полная стоимость у <b>{best_name}</b>: "
                    f"<b>{total_price}</b> (товар {item_price} + доставка "
                    f"{format_minor_price(shipping, currency_group.currency)})."
                )
            else:
                sections.append(
                    f"🏆 Самая низкая цена товара у <b>{best_name}</b>: "
                    f"<b>{item_price}</b>. Доставка сравнивается отдельно."
                )
            sections.append("Все предложения:")
            for position, offer in enumerate(
                currency_group.offers[:MAX_OFFERS_PER_PRODUCT], start=1
            ):
                sections.append(_offer_line(offer, position))
    if len(analysis.products) > MAX_PRODUCTS_SHOWN:
        sections.append(
            f"\nЕщё групп товаров найдено: {len(analysis.products) - MAX_PRODUCTS_SHOWN}."
        )
    if analysis.unverified_count:
        sections.append(
            f"\nНе включено в сравнение предложений без точного идентификатора: "
            f"{analysis.unverified_count}."
        )
    if analysis.unavailable_count:
        sections.append(
            f"\nИсключено предложений, отмеченных как отсутствующие в наличии: "
            f"{analysis.unavailable_count}."
        )
    return "\n".join(sections)


def format_search_report(report: SearchReport, query: str = "") -> str:
    if not report.configured_sources:
        if query.strip():
            return (
                "Автоматическая проверка цен пока не подключена: сейчас нет "
                "подтверждённого бесплатного источника данных.\n\n"
                "Можешь открыть поиск товара на самих площадках:\n"
                f"{_marketplace_search_links(query)}\n\n"
                "Это прямые поисковые ссылки, а не полученные ботом цены. "
                "Я не буду показывать непроверенные или выдуманные суммы."
            )
        return (
            "Пока не подключён ни один разрешённый источник каталога. "
            "Поэтому реальные цены с маркетплейсов ещё не получены. "
            "Механизм анализа уже готов; подключение источников выполняется отдельно."
        )

    checked = ", ".join(report.configured_sources)
    if not report.offers:
        message = f"Проверил источники: {escape(checked)}. Подходящих предложений не найдено."
        if report.failed_sources:
            failures = ", ".join(
                f"{escape(name)} ({escape(error)})"
                for name, error in sorted(report.failed_sources.items())
            )
            message += f"\nНе удалось проверить: {failures}."
        return message

    analysis = analyze_catalog_offers(report.offers)
    message = _format_analysis(analysis)
    message += f"\n\nПроверенные источники: {escape(checked)}."
    if report.failed_sources:
        failures = ", ".join(
            f"{escape(name)} ({escape(error)})"
            for name, error in sorted(report.failed_sources.items())
        )
        message += f" Не ответили: {failures}."
    return message
