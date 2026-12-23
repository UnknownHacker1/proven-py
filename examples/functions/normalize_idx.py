# Adapted; source and license in ../CREDITS.md
def _normalize_idx(index: int, total_length: int):
    return index if index >= 0 else index + total_length
