"""@proven: your Python function at native speed, with a machine-checked proof that it gives Python's answer."""
import builtins, functools, inspect, sys, textwrap, types
from .translate import BUILTINS, Unsupported
from .build import MISS, ProofFailed, build as _build, load as _load

__all__ = ["proven", "Unsupported", "ProofFailed"]

def _say(s): print(f"[proven] {s}", file=sys.stderr)

def _source(fn):
    """The function's source text, once it is sure to be what `fn` runs."""
    if not isinstance(fn, types.FunctionType) or hasattr(fn, "__wrapped__"): raise Unsupported("not a plain function")
    if fn.__closure__ or fn.__defaults__ or fn.__kwdefaults__: raise Unsupported("closures and default values")
    for b in BUILTINS:
        if b in fn.__code__.co_names and fn.__globals__.get(b, getattr(builtins, b)) is not _ORIGINAL[b]: raise Unsupported(f"{b} is redefined")
    src = textwrap.dedent(inspect.getsource(fn))
    parts = lambda c: (c.co_code, c.co_consts, c.co_names, c.co_varnames)
    same = [c for c in compile(src, "?", "exec", dont_inherit=True).co_consts if isinstance(c, types.CodeType) and c.co_name == fn.__name__]
    if not same or parts(same[0]) != parts(fn.__code__): raise Unsupported("the source file has changed since it was loaded")
    return src

_ORIGINAL = {b: getattr(builtins, b) for b in BUILTINS}

def proven(fn=None, *, strict=False, quiet=False):
    """Prove and compile `fn`. If that isn't possible, `fn` stays plain Python and `fn.why` says why (`strict=True` raises)."""
    if fn is None: return functools.partial(proven, strict=strict, quiet=quiet)
    native = why = folder = None
    try:
        folder, t, secs = _build(_source(fn), fn.__name__)
        native, keep = _load(folder)
        if secs and not quiet: _say(f"{fn.__name__}: proved and compiled in {secs:.1f}s")
    except (Unsupported, ProofFailed, OSError, RuntimeError, SyntaxError) as e:
        if strict: raise
        why = f"{type(e).__name__}: {str(e).splitlines()[0]}"
        if not quiet: _say(f"{fn.__name__} stays plain Python. {why}")
    if native is None:
        @functools.wraps(fn)
        def f(*a, **k): return fn(*a, **k)
    else:
        @functools.wraps(fn)
        def f(*a, **k):
            if not k:
                r = native(*a)
                if r is not MISS: return r
            return fn(*a, **k)                      # Python decides: huge numbers, errors, other types
    f.python = fn; f.native = native; f.why = why; f.folder = folder; f.is_proven = native is not None
    if native is not None: f.miss = MISS; f._keep = keep
    return f
