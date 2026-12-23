# Adapted; source and license in ../CREDITS.md
def flip_index(i: int, n: int):
    """Reorder qubit indices from largest to smallest.

    >>> from sympy.physics.quantum.qasm import flip_index
    >>> flip_index(0, 2)
    1
    >>> flip_index(1, 2)
    0
    """
    return n - i - 1
