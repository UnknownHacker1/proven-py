# Adapted; source and license in ../CREDITS.md
def _swiglu_width(hidden_size: int, expansion_ratio: int):
    """The research code's atom-stack FFN width: expand, halve for the SwiGLU gate, round up to 256."""
    return (expansion_ratio * (hidden_size // 3) * 2 + 255) // 256 * 256
