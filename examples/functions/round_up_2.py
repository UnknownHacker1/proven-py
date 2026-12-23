# Adapted; source and license in ../CREDITS.md
def _round_up(x: int, y: int):
    """Round *x* up to the nearest multiple of *y*."""
    return (x + y - 1) // y * y
