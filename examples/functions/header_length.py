# Adapted; source and license in ../CREDITS.md
def header_length(bytearray: list[int]):
    """Return the length of s when it is encoded with base64."""
    groups_of_3, leftover = divmod(len(bytearray), 3)
    n = groups_of_3 * 4
    if leftover:
        n += 4
    return n
