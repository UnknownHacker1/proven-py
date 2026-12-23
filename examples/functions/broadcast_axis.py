# Adapted; source and license in ../CREDITS.md
def _broadcast_axis(a: int, b: int):
    """
    Raises
    ------
    ValueError if broadcast fails
    """
    if a == b:
        return a
    elif a == 1:
        return b
    elif b == 1:
        return a
    else:
        raise ValueError('failed to broadcast {0} and {1}'.format(a, b))
