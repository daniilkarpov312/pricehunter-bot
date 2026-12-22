from urllib.parse import urlparse


MARKETPLACES = {
    "wildberries": "Wildberries",
    "ozon": "Ozon",
    "market.yandex": "Яндекс Маркет",
    "beru": "Яндекс Маркет",
}


def detect_marketplace(url: str) -> str | None:
    try:
        host = (urlparse(url.strip()).hostname or "").lower()
    except ValueError:
        return None

    if host.startswith("www."):
        host = host[4:]

    for domain, name in MARKETPLACES.items():
        if host == domain or host.endswith("." + domain):
            return name
    return None


def looks_like_url(value: str) -> bool:
    value = value.strip().lower()
    return value.startswith("https://") or value.startswith("http://")
