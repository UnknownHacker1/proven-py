# Adapted; source and license in ../CREDITS.md
def get_padded_n(n: int, block_n: int):
    return (n + block_n - 1) // block_n * block_n
