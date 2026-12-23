# Adapted; source and license in ../CREDITS.md
def _normalize_dim(dim: int, ndim: int):
    return dim + ndim if dim < 0 else dim
