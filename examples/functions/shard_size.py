# Adapted; source and license in ../CREDITS.md
def _shard_size(size: int, num_shards: int, rank: int):
    """The number of elements ``rank`` holds when ``size`` elements are sharded.

    DTensor pads ``size`` to ``num_shards`` chunks of ``ceil(size / num_shards)``
    elements and drops the padding, so the trailing ranks can get fewer elements
    or none. Same as ``Shard.local_shard_size_and_offset`` for an int size,
    without its symbolic-shape handling, which costs more than this whole check.
    """
    full = -(-size // num_shards)
    return max(0, min(full, size - rank * full))
