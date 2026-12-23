# Adapted; source and license in ../CREDITS.md
def is_unicode_scalar_value(codepoint: int):
    return 0 <= codepoint <= 55295 or 57344 <= codepoint <= 1114111
