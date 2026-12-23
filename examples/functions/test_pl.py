# Adapted; source and license in ../CREDITS.md
def _test_pl(fc: int, q: int, pl: int):
    if q > pl // 2:
        q = q - pl
    if not q:
        return True
    return fc % q == 0
