from urllib.parse import urlparse


MARKETPLACES = {
    "wildberries.ru": "Wildberries",
    "wildberries.by": "Wildberries",
    "ozon.ru": "Ozon",
    "ozon.by": "Ozon",
    "market.yandex.ru": "Яндекс Маркет",
    "market.yandex.by": "Яндекс Маркет",
    "market.yandex.kz": "Яндекс Маркет",
    "beru.ru": "Яндекс Маркет",
}


def detect_marketplace(url: str) -> str | None:
    """Return a marketplace name only for a recognized marketplace host."""
    try:
        parsed = urlparse(url.strip())
        if parsed.scheme not in {"http", "https"}:
            return None
        host = (parsed.hostname or "").lower().rstrip(".")
    except ValueError:
        return None

    if host.startswith("www."):
        host = host[4:]

    for domain, name in MARKETPLACES.items():
        if host == domain or host.endswith("." + domain):
            return name
    return None


def looks_like_url(value: str) -> bool:
    try:
        parsed = urlparse(value.strip())
        return parsed.scheme in {"http", "https"} and bool(parsed.hostname)
    except ValueError:
        return False
