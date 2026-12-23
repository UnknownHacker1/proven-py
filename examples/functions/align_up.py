# Adapted; source and license in ../CREDITS.md
def _align_up(value: int, alignment: int):
    """Round ``value`` up to the next multiple of ``alignment``.

    Adding ``alignment - 1`` pushes any value past the boundary it belongs to and
    the floor division truncates back down to it, so a value already on a
    boundary comes back unchanged. At most ``alignment - 1`` is added, which is
    what bounds the padding a dtype boundary can cost.

    Args:
        value: Byte count or offset to round up.
        alignment: Boundary to round to, always a power of two here: either a
            dtype's element size or ``_MAX_ALIGNMENT``.

    Returns:
        The smallest multiple of ``alignment`` that is at least ``value``, for
        example 8 for both ``(1, 8)`` and ``(8, 8)``, and 16 for ``(9, 8)``.
    """
    return (value + alignment - 1) // alignment * alignment
