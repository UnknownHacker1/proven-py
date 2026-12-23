# Adapted; source and license in ../CREDITS.md
def below_or_on_diag(r: int, r_blk_size: int, c: int, c_blk_size: int):
    return (r + 1) * r_blk_size - 1 > c * c_blk_size
