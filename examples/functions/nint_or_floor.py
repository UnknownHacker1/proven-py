# Adapted; source and license in ../CREDITS.md
def _nint_or_floor(p: int, q: int):
    w, r = divmod(p, q)
    if abs(r) <= abs(q) // 2:
        return w
    return w + 1
