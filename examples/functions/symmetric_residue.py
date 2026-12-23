# Adapted; source and license in ../CREDITS.md
def symmetric_residue(a: int, m: int):
    """Return the residual mod m such that it is within half of the modulus.

    >>> from sympy.ntheory.modular import symmetric_residue
    >>> symmetric_residue(1, 6)
    1
    >>> symmetric_residue(4, 6)
    -2
    """
    a = a % m
    if a <= m // 2:
        return a
    return a - m
