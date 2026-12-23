# Adapted; source and license in ../CREDITS.md
def _compute_last_ind(dim_size: int, index_const: int):
    if index_const > 0:
        return dim_size - index_const
    else:
        return dim_size
