# Adapted; source and license in ../CREDITS.md
def can_relayout_wgmma_2x_to_wgmma(bitwidth: int):
    return bitwidth in {4, 8, 16}
