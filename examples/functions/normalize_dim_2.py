# Adapted; source and license in ../CREDITS.md
def normalize_dim(dim: int, ndim: int):
    return dim if dim >= 0 else dim + ndim
