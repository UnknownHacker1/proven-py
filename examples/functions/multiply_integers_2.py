# Adapted; source and license in ../CREDITS.md
def multiply_integers(li: list[int]):
    out = 1
    for elem in li:
        out = out * elem
    return out
