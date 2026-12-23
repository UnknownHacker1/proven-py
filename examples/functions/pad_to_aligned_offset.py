# Adapted; source and license in ../CREDITS.md
def pad_to_aligned_offset(offset: int, alignment: int=256):
    """
    Pad the provided offset to a well-aligned value.
    """
    return (offset + alignment - 1) // alignment * alignment
