# Adapted; source and license in ../CREDITS.md
def _numel(shape: list[int]):
    numel = 1
    for size in shape:
        numel *= size
    return numel
