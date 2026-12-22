from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProductIdentity:
    brand: str | None = None
    model: str | None = None
    barcode: str | None = None
    title: str = ""


def normalize_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"[^\w]+", " ", value, flags=re.UNICODE)
    return " ".join(value.split())


def same_product(left: ProductIdentity, right: ProductIdentity) -> bool:
    """Conservative identity check: fuzzy title similarity is never treated as exact."""
    if left.barcode and right.barcode:
        return left.barcode.isdigit() and left.barcode == right.barcode
    if left.brand and right.brand and left.model and right.model:
        return (
            normalize_text(left.brand) == normalize_text(right.brand)
            and normalize_text(left.model) == normalize_text(right.model)
        )
    return False
