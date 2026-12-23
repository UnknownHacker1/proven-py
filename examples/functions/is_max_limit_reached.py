# Adapted; source and license in ../CREDITS.md
def _is_max_limit_reached(current: int, maximum: int=-1):
    """Check if the limit has been reached (if enabled).

    Args:
        current: the current value
        maximum: the maximum value (or -1 to disable limit)

    Returns:
        bool: whether the limit has been reached

    """
    return maximum != -1 and current >= maximum
