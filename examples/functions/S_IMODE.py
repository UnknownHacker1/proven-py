# Adapted; source and license in ../CREDITS.md
def S_IMODE(mode: int):
    """Return the portion of the file's mode that can be set by
    os.chmod().
    """
    return mode & 4095
