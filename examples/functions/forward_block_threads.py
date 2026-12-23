# Adapted; source and license in ../CREDITS.md
def _forward_block_threads(n: int):
    if n >= 24576:
        return 1024
    if n >= 12288:
        return 512
    return 256
