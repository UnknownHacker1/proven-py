# Adapted; source and license in ../CREDITS.md
def _ha_position_to_percent100ths(position: int):
    """Convert a HA 0-100 cover position to a Matter percent100ths value."""
    return (100 - position) * 100
