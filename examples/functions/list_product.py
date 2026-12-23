# Adapted; source and license in ../CREDITS.md
def _list_product(lst: list[int]):
    """Computes product of element of the list."""
    result = 1
    for item in lst:
        result *= item
    return result
