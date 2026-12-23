# Adapted; source and license in ../CREDITS.md
def _round_up_to_multiple(x: int, multiple: int):
    return (x + multiple - 1) // multiple * multiple
