# Adapted; source and license in ../CREDITS.md
def check_non_negative(array: list[int]):
    non_negative = False
    for val in array:
        if val < 0:
            non_negative = True
    return non_negative
