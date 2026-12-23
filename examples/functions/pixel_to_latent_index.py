# Adapted; source and license in ../CREDITS.md
def pixel_to_latent_index(pixel_frame: int, temporal_compression_ratio: int=8):
    """Map a pixel frame sitting on a latent border to its latent index."""
    if pixel_frame < 0:
        raise ValueError(f'`pixel_frame` must be >= 0, got {pixel_frame}')
    if pixel_frame % temporal_compression_ratio != 0:
        raise ValueError(f'Pixel frame {pixel_frame} is not on the x{temporal_compression_ratio} latent border')
    return pixel_frame // temporal_compression_ratio
