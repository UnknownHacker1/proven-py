# Adapted; source and license in ../CREDITS.md
def is_retryable_status(status: int):
    """
    Whether a request that failed with this HTTP status may succeed when simply sent again.

    Server errors (5xx, except 501 Not Implemented), timeouts (408), rate limiting (429) and
    conflicts (409, e.g. a concurrent update) are retryable. Other client errors (bad request,
    unauthenticated, forbidden, not found) are not: the request or the access has to change first.
    """
    return status in (408, 409, 429) or (status >= 500 and status != 501)
