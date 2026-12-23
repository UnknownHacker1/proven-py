# Adapted; source and license in ../CREDITS.md
def vec_size(itemsize: int):
    """16-byte vectorized loads: fp32->4, fp64->2, fp16/bf16->8."""
    return max(1, 16 // max(1, itemsize))
