# Adapted; source and license in ../CREDITS.md
def _spdiags_max_nnz_per_diag(rows: int, cols: int, diag_cols: int):
    non_positive_offset_max = min(rows, diag_cols)
    positive_offset_max = max(min(cols, diag_cols) - 1, 0)
    return max(non_positive_offset_max, positive_offset_max, 0)
