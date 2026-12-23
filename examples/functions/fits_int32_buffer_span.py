# Adapted; source and license in ../CREDITS.md
def _fits_int32_buffer_span(rows_m: int, n: int, itemsize: int):
    """Whether a contiguous (rows_m, n) tensor fits FlyDSL buffer indexing.

    The byte span gets the wider bound because it lands in the descriptor's
    num_records, which is unsigned; kernels index elements with signed int32.
    """
    int32_max = (1 << 31) - 1
    uint32_max = (1 << 32) - 1
    return 0 < rows_m <= int32_max and 0 < n <= int32_max and (rows_m * n <= int32_max) and (rows_m * n * itemsize <= uint32_max)
