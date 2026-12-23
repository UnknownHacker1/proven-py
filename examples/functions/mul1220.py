# Adapted; source and license in ../CREDITS.md
def _mul1220(num1: int, num2: int):
    """Multiply two numbers in 12.20 fixed point format."""
    return num1 * num2 >> 20
