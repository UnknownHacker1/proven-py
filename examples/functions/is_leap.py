# Adapted; source and license in ../CREDITS.md
def _is_leap(year: int):
    """year -> 1 if leap year, else 0."""
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
