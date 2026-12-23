# Adapted; source and license in ../CREDITS.md
def product(shape: list[int]):
    count = 1
    for size in shape:
        count *= size
    return count
