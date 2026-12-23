# Adapted; source and license in ../CREDITS.md
def _fused_rms_norm_fwd_perf_wins(rows_m: int, n: int):
    return 4096 <= n < 8192 and rows_m >= 8192 or (8192 <= n < 16384 and rows_m >= 4096) or (16384 <= n <= 114688 and rows_m >= 2048)
