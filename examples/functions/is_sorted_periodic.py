# Adapted; source and license in ../CREDITS.md
def is_sorted_periodic(lst: list[int]):
    """Verify that seasons provided to SeasonResampler are in order."""
    n = len(lst)
    wrap_point = -1
    for i in range(1, n):
        if lst[i] < lst[i - 1]:
            wrap_point = i
            break
    if wrap_point == -1:
        return True
    for i in range(1, wrap_point):
        if lst[i] < lst[i - 1]:
            return False
    for i in range(wrap_point + 1, n):
        if lst[i] < lst[i - 1]:
            return False
    return lst[-1] <= lst[0]
