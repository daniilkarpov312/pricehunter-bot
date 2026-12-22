from __future__ import annotations

from urllib.parse import urlparse


MARKETPLACE_DOMAINS = {
    "wildberries.ru": "Wildberries",
    "wildberries.by": "Wildberries",
    "ozon.ru": "Ozon",
    "ozon.by": "Ozon",
    "market.yandex.ru": "Яндекс Маркет",
    "market.yandex.by": "Яндекс Маркет",
    "market.yandex.kz": "Яндекс Маркет",
    "beru.ru": "Яндекс Маркет",
}


def normalize_url(value: str) -> str | None:
    candidate = value.strip()
    if not candidate:
        return None
    if "://" not in candidate:
        candidate = "https://" + candidate
    try:
        parsed = urlparse(candidate)
        host = parsed.hostname
        if parsed.scheme not in {"http", "https"} or not host:
            return None
        if parsed.username or parsed.password or any(ch.isspace() for ch in host):
            return None
        if "." not in host or host.startswith(".") or host.endswith("."):
            return None
        return parsed.geturl()
    except ValueError:
        return None


def detect_marketplace(url: str) -> str | None:
    normalized = normalize_url(url)
    if not normalized:
        return None
    host = (urlparse(normalized).hostname or "").lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    for domain, name in MARKETPLACE_DOMAINS.items():
        if host == domain or host.endswith("." + domain):
            return name
    return None


def looks_like_url(value: str) -> bool:
    return normalize_url(value) is not None
