# Adapted; source and license in ../CREDITS.md
def is_contiguous(dims: list[int], strides: list[int], itemsize: int):
    """Is the given shape, strides, and itemsize of C layout?

    Note: The code is usable as a numba-compiled function
    """
    nd = len(dims)
    innerax = nd - 1
    while innerax > -1 and dims[innerax] <= 1:
        innerax -= 1
    if innerax < 0:
        return True
    if itemsize != strides[innerax]:
        return False
    outerax = 0
    while outerax < innerax and dims[outerax] <= 1:
        outerax += 1
    ax = innerax
    while ax > outerax:
        if strides[ax] * dims[ax] != strides[ax - 1]:
            return False
        ax -= 1
    return True
