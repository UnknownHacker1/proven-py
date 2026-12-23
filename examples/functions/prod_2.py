# Adapted; source and license in ../CREDITS.md
def _prod(a: list[int]):
    p = 1
    for x in a:
        p *= x
    return p
