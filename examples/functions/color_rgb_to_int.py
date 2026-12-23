# Adapted; source and license in ../CREDITS.md
def color_rgb_to_int(red: int, green: int, blue: int):
    """Return a RGB color as an integer."""
    return red * 256 * 256 + green * 256 + blue
