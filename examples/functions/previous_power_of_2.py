# Adapted; source and license in ../CREDITS.md
def _previous_power_of_2(n: int):
    power = 1
    while power * 2 <= n:
        power <<= 1
    return power
