# Adapted; source and license in ../CREDITS.md
def encode_addr(x: int):
    result = (x & 262143) >> 4
    if result << 4 != x:
        raise ValueError(f'Cannot encode value in an MMA descriptor: {x}')
    return result
