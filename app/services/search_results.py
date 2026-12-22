from __future__ import annotations

from html import escape

from app.marketplaces.base import ProductOffer
from app.services.offer_analysis import CatalogAnalysis, analyze_catalog_offers
from app.services.search import SearchReport

CURRENCY_SYMBOLS = {"RUB": "₽", "USD": "$", "EUR": "€"}
MAX_PRODUCTS_SHOWN = 3
MAX_OFFERS_PER_PRODUCT = 3


def format_minor_price(amount: int, currency: str) -> str:
    """Format integer minor currency units without losing precision."""
    whole, fraction = divmod(amount, 100)
    formatted_whole = f"{whole:,}".replace(",", " ")
    symbol = CURRENCY_SYMBOLS.get(currency, currency)
    return f"{formatted_whole},{fraction:02d} {symbol}"


def _offer_line(offer: ProductOffer, position: int) -> str:
    parts = [
        f"{position}. <b>{escape(offer.marketplace)}</b> — "
        f"{format_minor_price(offer.price_minor, offer.currency)}"
    ]
    if offer.shipping_minor is not None:
        parts.append(
            f"доставка {format_minor_price(offer.shipping_minor, offer.currency)}"
        )
    if offer.seller:
        parts.append(f"продавец: {escape(offer.seller)}")
    if offer.seller_rating is not None:
        parts.append(f"рейтинг: {offer.seller_rating:.1f}/5")
    if offer.in_stock is False:
        parts.append("нет в наличии")
    details = " · ".join(parts[1:])
    return f"{parts[0]}\n{details}\n<a href=\"{escape(offer.url, quote=True)}\">Открыть товар</a>"


def _format_analysis(analysis: CatalogAnalysis) -> str:
    if not analysis.products:
        return (
            "Нашёл предложения, но источники не передали достаточно точных "
            "идентификаторов товара (штрихкод или бренд и модель). "
            "Не буду выдавать похожие товары за одинаковые."
        )

    sections = ["<b>Результаты анализа предложений</b>"]
    for product_index, product in enumerate(
        analysis.products[:MAX_PRODUCTS_SHOWN], start=1
    ):
        sections.append(f"\n<b>{product_index}. {escape(product.title)}</b>")
        for currency_group in product.analyses:
            basis = (
                "цена товара + доставка"
                if currency_group.comparison_basis == "total_price"
                else "цена товара; стоимость доставки известна не для всех"
            )
            sections.append(f"Валюта: {currency_group.currency}. Сравнение: {basis}.")
            sections.append(
                "🏆 Лучшее предложение: "
                f"<b>{escape(currency_group.best_offer.marketplace)}</b> — "
                f"<b>{format_minor_price(currency_group.best_offer.price_minor, currency_group.currency)}</b>"
            )
            if currency_group.best_offer.shipping_minor is not None:
                sections.append(
                    "Доставка: "
                    f"{format_minor_price(currency_group.best_offer.shipping_minor, currency_group.currency)}"
                )
            sections.append("Другие варианты:")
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
    return "\n".join(sections)


def format_search_report(report: SearchReport) -> str:
    if not report.configured_sources:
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
