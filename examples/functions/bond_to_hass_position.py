# Adapted; source and license in ../CREDITS.md
def _bond_to_hass_position(bond_position: int):
    """Convert bond 0-open 100-closed to hass 0-closed 100-open."""
    return abs(bond_position - 100)
