# Adapted; source and license in ../CREDITS.md
def _flatten_index(indices: list[int], width: list[int]):
    result = indices[0]
    for d in range(1, len(indices)):
        result = width[d] * result + indices[d]
    return result
