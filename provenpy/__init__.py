# Copyright 2026 Abdelrahman Teima, https://github.com/UnknownHacker1/proven-py
# SPDX-License-Identifier: Apache-2.0
"""@proven: your Python function at native speed, with a machine-checked proof that it gives Python's answer."""
import builtins, functools, inspect, math, sys, textwrap, types
from .translate import BUILTINS, Unsupported
from .build import MISS, ProofFailed, build as _build, load as _load

__all__ = ["proven", "Unsupported", "ProofFailed"]

def _say(s): print(f"[proven] {s}", file=sys.stderr)

def _names(code):
    """the names of globals and attributes that the function uses, with those of the generators inside it"""
    return set(code.co_names).union(*(_names(c) for c in code.co_consts if isinstance(c, types.CodeType)))

def _guard(fn):
    """-> a test that what `fn` calls is still Python's own, since a program may give `min` another meaning later. None if it calls nothing."""
    used = [(b, _ORIGINAL[b]) for b in BUILTINS if b in _names(fn.__code__)]; G, own = fn.__globals__, fn.__builtins__
    if "math" in _names(fn.__code__): used.append(("math", math))
    if not used: return None
    def same():
        for b, v in used:
            if G.get(b, None if b == "math" else own.get(b)) is not v: return False
        return math.gcd is _GCD
    return same

def _source(fn):
    """The function's source text, once it is sure to be what `fn` runs."""
    if not isinstance(fn, types.FunctionType) or hasattr(fn, "__wrapped__"): raise Unsupported("not a plain function")
    if fn.__closure__ or fn.__kwdefaults__: raise Unsupported("closures and keyword-only parameters")
    if fn.__code__.co_flags & (inspect.CO_GENERATOR | inspect.CO_COROUTINE | inspect.CO_ASYNC_GENERATOR): raise Unsupported("it is a generator or async")
    same = _guard(fn)
    if same and not same(): raise Unsupported("a function that it calls is redefined")
    src = textwrap.dedent(inspect.getsource(fn))
    def parts(c): return c.co_code, [parts(x) if isinstance(x, types.CodeType) else (type(x), x) for x in c.co_consts], c.co_names, c.co_varnames
    def compiled(text): return [parts(c) for c in compile(text, "?", "exec", dont_inherit=True).co_consts if isinstance(c, types.CodeType) and c.co_name == fn.__name__][:1]
    # Python compiles math.gcd(...) a little differently in a file that imports math
    if [parts(fn.__code__)] not in (compiled(src), compiled("import math\n" + src)): raise Unsupported("the source file has changed since it was loaded")
    return src

_ORIGINAL = {b: getattr(builtins, b) for b in BUILTINS}; _GCD = math.gcd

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
        count = len(t.params); same = _guard(fn)
        @functools.wraps(fn)
        def f(*a, **k):
            if not k and (same is None or same()):
                r = native(*a) if len(a) == count or not fn.__defaults__ else native(*a, *fn.__defaults__[len(a) - count:])
                if r is not MISS: return r
            return fn(*a, **k)                      # Python decides: huge numbers, errors, other types
    f.python = fn; f.native = native; f.why = why; f.folder = folder; f.is_proven = native is not None
    if native is not None: f.miss = MISS; f._keep = keep
    return f
