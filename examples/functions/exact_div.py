# Adapted; source and license in ../CREDITS.md
def exact_div(a: int, b: int):
    """Divide an integer a by a integer b and error out if there is a remainder."""
    quotient, remainder = divmod(a, b)
    if remainder:
        raise ValueError(f'Division of {a} by {b} is not exact: remainder = {remainder!r} != 0')
    return quotient
