# Adapted; source and license in ../CREDITS.md
def _get_feat_extract_output_lengths(input_lengths: int, n_window: int=50):
    """
    Computes the output length of the convolutional layers and the output length of the audio encoder
    """
    chunk_len = n_window * 2
    input_lengths_leave = input_lengths % chunk_len
    feat_lengths = (input_lengths_leave - 1) // 2 + 1
    return ((feat_lengths - 1) // 2 + 1 - 1) // 2 + 1 + input_lengths // chunk_len * 13
