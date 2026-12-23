# Adapted; source and license in ../CREDITS.md
def _grid_size(L: int, block: int, sm_count: int, grid_mult: int=4):
    by_work = (L + block - 1) // block
    return max(1, min(by_work, sm_count * grid_mult))
