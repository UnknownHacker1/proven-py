# Adapted; source and license in ../CREDITS.md
def find_multiple(n: int, k: int):
    if n % k == 0:
        return n
    return n + k - n % k
