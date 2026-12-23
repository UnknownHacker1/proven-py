# Adapted; source and license in ../CREDITS.md
def RGB(red: int, green: int, blue: int):
    return red + (green << 8) + (blue << 16)
