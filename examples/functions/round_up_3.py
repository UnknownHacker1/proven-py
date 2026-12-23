# Adapted; source and license in ../CREDITS.md
def _round_up(i: int, n: int):
    return (i + n - 1) // n * n
