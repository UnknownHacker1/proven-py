# Adapted; source and license in ../CREDITS.md
def _log2i(n: int):
    """Integer log2, matching NCCL's log2i (floor of log2)."""
    if n <= 0:
        return 0
    r = 0
    while n > 1:
        n >>= 1
        r += 1
    return r
