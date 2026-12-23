# Adapted; source and license in ../CREDITS.md
def _get_warmup_ops(rank: int, n_local_stages: int, microbatches_per_round: int, pp_group_size: int, n_microbatches: int, multiply_factor: int=2):
    """
    Calculate the number of warmup operations for interleaved schedules.
    """
    warmups_ops_last_stage = (n_local_stages - 1) * microbatches_per_round
    warmup_ops = warmups_ops_last_stage + multiply_factor * (pp_group_size - 1 - rank)
    return min(warmup_ops, n_microbatches * n_local_stages)
