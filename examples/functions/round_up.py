# Adapted; source and license in ../CREDITS.md
def _round_up(n: int, unit: int):
    return -(-n // unit) * unit
