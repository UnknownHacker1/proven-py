# Adapted; source and license in ../CREDITS.md
def _clamp(value: int, low: int, high: int):
    return max(low, min(high, value))
