# Adapted; source and license in ../CREDITS.md
def get_num_patches_budget(num_images: int, merge_size: int, min_num_patches: int, max_num_patches: int, max_model_len: int):
    """
    Every image of a call gets the same patch budget: the context length (in pre-pixel-shuffle patches),
    clamped to `[min_num_patches, max_num_patches]`.
    """
    num_patches = max((max_model_len - 4) * merge_size ** 2, min_num_patches * num_images)
    if max_num_patches:
        num_patches = min(num_patches, max_num_patches)
    return max(num_patches, min_num_patches)
