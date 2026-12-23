# Adapted; source and license in ../CREDITS.md
def _total_size(shape_values: list[int]):
    """Given list of tensor shape values, returns total size.
  If shape_values contains tensor values (which are results of
  array_ops.shape), then it returns a scalar tensor.
  If not, it returns an integer."""
    result = 1
    for val in shape_values:
        result *= val
    return result
