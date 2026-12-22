from __future__ import annotations


def should_notify_price_drop(
    previous_price_minor: int | None,
    current_price_minor: int,
    target_price_minor: int | None = None,
) -> bool:
    """Return true for a new price drop or target crossing, never for a first sample."""
    if current_price_minor <= 0 or previous_price_minor is None:
        return False
    if previous_price_minor <= 0 or current_price_minor >= previous_price_minor:
        return False
    if target_price_minor is not None:
        return current_price_minor <= target_price_minor < previous_price_minor
    return True
