# Adapted; source and license in ../CREDITS.md
def _bytes_for_bits(count: int):
    """Bytes holding ``count`` bits: a validity bitmap or boolean values."""
    return (count + 7) // 8
