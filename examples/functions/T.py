# Adapted; source and license in ../CREDITS.md
def T(j: int, bias: int):
    res = 36 * (j + 1) - bias
    if res < 1:
        return 1
    if res > 26:
        return 26
    return res
