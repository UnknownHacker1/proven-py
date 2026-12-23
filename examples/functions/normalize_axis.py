# Adapted; source and license in ../CREDITS.md
def _normalize_axis(axis: int, ndim: int):
    """Validate an axis index for an array with ``ndim`` dimensions and normalize it.

    Parameters
    ----------
    axis : int
        Candidate axis index (supports negative indexing).
    ndim : int
        Number of dimensions in the target array.

    Returns
    -------
    norm_axis : int
        Non-negative axis index in ``[0, ndim)``.

    Raises
    ------
    ParameterShapeError
        If ``axis`` is outside ``[-ndim, ndim)``.
    """
    if axis < -ndim or axis >= ndim:
        raise ParameterShapeError(f'axis={axis} is out of bounds for ndim={ndim}')
    return axis % ndim
