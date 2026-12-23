# Adapted; source and license in ../CREDITS.md
def video_latent_num_frames(num_frames: int, frames_per_chunk: int, latents_per_chunk: int):
    """
    The number of latent frames the video VAE produces for a `17 * n + 5` frame count.

    Args:
        num_frames (`int`): An aligned number of frames.

    Returns:
        `int`: The number of latent frames, `5 * n + 2`.
    """
    if num_frames % frames_per_chunk != latents_per_chunk:
        raise ValueError(f'`num_frames` must be of the form {frames_per_chunk} * n + {latents_per_chunk}, got {num_frames}.')
    return (num_frames - latents_per_chunk) // frames_per_chunk * latents_per_chunk + 2
