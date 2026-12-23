# Adapted; source and license in ../CREDITS.md
def wrap_index_literal(idx: int, size: int):
    if idx < 0:
        if idx <= -size:
            return 0
        else:
            return idx + size
    elif idx >= size:
        return size
    else:
        return idx
