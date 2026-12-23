# Adapted; source and license in ../CREDITS.md
def _get_feat_extract_output_lengths(input_lengths: int):
    """
    Computes the output length of the convolutional layers and the output length of the audio encoder
    """
    input_lengths = (input_lengths - 1) // 2 + 1
    return (input_lengths - 2) // 2 + 1
