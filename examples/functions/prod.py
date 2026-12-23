# Adapted; source and license in ../CREDITS.md
def _prod(dims: list[int]):
    p = 1
    for v in dims:
        p *= v
    return p
