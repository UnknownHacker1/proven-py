# Adapted; source and license in ../CREDITS.md
def len_b(bstring: list[int]):
    groups_of_3, leftover = divmod(len(bstring), 3)
    return groups_of_3 * 4 + (4 if leftover else 0)
