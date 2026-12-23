# Adapted; source and license in ../CREDITS.md
def causal_mask_function(batch_idx: int, head_idx: int, q_idx: int, kv_idx: int):
    """
    This creates a basic lower-diagonal causal mask.
    """
    return kv_idx <= q_idx
