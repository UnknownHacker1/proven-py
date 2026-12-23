# Adapted; source and license in ../CREDITS.md
def _aligned_offset(offset: int, alignment: int):
    return -(-offset // alignment) * alignment
