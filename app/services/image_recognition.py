from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class ImageSearchQuery:
    brand: str | None = None
    model: str | None = None
    product_type: str | None = None
    confidence: float = 0.0


class ImageRecognizer(Protocol):
    async def recognize(self, image_bytes: bytes) -> ImageSearchQuery:
        """Extract search terms from an image using a configured vision provider."""


class ImageRecognitionNotConfigured(RuntimeError):
    pass
