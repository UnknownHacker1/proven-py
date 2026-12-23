# Adapted; source and license in ../CREDITS.md
def _u32_to_i32(x: int):
    return x - (1 << 32) if x >= 1 << 31 else x
