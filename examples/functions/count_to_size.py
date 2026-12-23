# Adapted; source and license in ../CREDITS.md
def _count_to_size(count: int):
    if count < 1 << 8:
        return 1
    elif count < 1 << 16:
        return 2
    elif count < 1 << 32:
        return 4
    else:
        return 8
