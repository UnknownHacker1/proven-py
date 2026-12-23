# Adapted; source and license in ../CREDITS.md
def _next_power_of_2(n: int):
    power = 1
    while power < n:
        power <<= 1
    return power
