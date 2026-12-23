# Adapted; source and license in ../CREDITS.md
def _round_up(x: int, m: int):
    return (x + m - 1) // m * m
