# Adapted; source and license in ../CREDITS.md
def _shape_prod(values: list[int]):
    result = 1
    for val in values:
        result *= val
    return result
