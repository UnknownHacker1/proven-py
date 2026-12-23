# Adapted; source and license in ../CREDITS.md
def _hass_to_bond_position(hass_position: int):
    """Convert hass 0-closed 100-open to bond 0-open 100-closed."""
    return 100 - hass_position
