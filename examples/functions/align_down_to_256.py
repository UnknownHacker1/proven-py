# Adapted; source and license in ../CREDITS.md
def align_down_to_256(value: int):
    return value >> 8 << 8
