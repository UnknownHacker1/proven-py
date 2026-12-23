# Adapted; source and license in ../CREDITS.md
def _num_warps(n_cols: int):
    if n_cols <= 2048:
        return 4
    return 8
