# Adapted; source and license in ../CREDITS.md
def _invalid_origin(origin: int, lenw: int):
    return origin < -(lenw // 2) or origin > (lenw - 1) // 2
