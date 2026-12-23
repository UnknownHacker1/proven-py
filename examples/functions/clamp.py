# Adapted; source and license in ../CREDITS.md
def _clamp(x: int, lo: int, hi: int):
    return max(lo, min(hi, x))
