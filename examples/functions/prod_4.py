# Adapted; source and license in ../CREDITS.md
def prod(x: list[int]):
    r = 1
    for i in x:
        r *= i
    return r
