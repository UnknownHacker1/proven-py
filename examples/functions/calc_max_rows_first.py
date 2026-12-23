# Adapted; source and license in ../CREDITS.md
def calc_max_rows_first(max_rows: int):
    """Calculate the first rows to maintain the max number of rows."""
    return max_rows // 2 + max_rows % 2
