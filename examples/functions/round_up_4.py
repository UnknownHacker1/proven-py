# Adapted; source and license in ../CREDITS.md
def round_up(x: int, y: int):
    """Rounds up x to nearest multiple of y"""
    return (x + y - 1) // y * y
