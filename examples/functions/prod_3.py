# Adapted; source and license in ../CREDITS.md
def _prod(xs: list[int]):
    """Compute product of a list"""
    prod = 1
    for x in xs:
        prod *= x
    return prod
