# Adapted; source and license in ../CREDITS.md
def _should_update_progress(done: int, total: int):
    return done == total or done % 100 == 0
