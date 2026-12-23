# Adapted; source and license in ../CREDITS.md
def is_aligned(dim: int, align_size: int):
    """Check if dimension is aligned to the given alignment size."""
    return dim % align_size == 0
