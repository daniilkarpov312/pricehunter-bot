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
    """Normalize descriptive text, where punctuation is usually insignificant."""
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"[^\w]+", " ", value, flags=re.UNICODE)
    return " ".join(value.split())


def normalize_model(value: str) -> str:
    """Normalize model identifiers conservatively; keep punctuation significant."""
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(value.split())


def same_product(left: ProductIdentity, right: ProductIdentity) -> bool:
    """Conservative identity check: fuzzy title similarity is never treated as exact."""
    if left.barcode and right.barcode:
        return left.barcode.isdigit() and left.barcode == right.barcode
    if left.brand and right.brand and left.model and right.model:
        left_brand = normalize_text(left.brand)
        right_brand = normalize_text(right.brand)
        left_model = normalize_model(left.model)
        right_model = normalize_model(right.model)
        return bool(
            left_brand
            and right_brand
            and left_model
            and right_model
            and left_brand == right_brand
            and left_model == right_model
        )
    return False
