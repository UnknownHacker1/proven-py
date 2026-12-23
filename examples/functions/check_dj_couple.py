# Adapted; source and license in ../CREDITS.md
def _check_dj_couple(dj1: int, dj2: int, dj3: int):
    """check if three angular momenta couple"""
    if (dj1 + dj2 + dj3) % 2 != 0:
        return False
    if dj1 > dj2 + dj3:
        return False
    if dj2 > dj1 + dj3:
        return False
    if dj3 > dj1 + dj2:
        return False
    return True
