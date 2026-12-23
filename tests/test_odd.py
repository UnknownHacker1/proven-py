"""Odd Python: every answer has to be Python's own, errors included."""
import pathlib, sys, tempfile, types
root = pathlib.Path(__file__).parent.parent; sys.path.insert(0, str(root))
from provenpy import proven
bad = 0
def show(ok, name, note=""):
    global bad; bad += not ok; print("ok  " if ok else "BAD ", name, note, flush=True)
def out(f, a):
    try: r = f(*a)
    except Exception as e: return type(e).__name__
    return "generator" if isinstance(r, types.GeneratorType) else (type(r).__name__, r)

BODIES = {
 "a yield after the return": "    return n\n    yield", "a yield that is never reached": "    if False: yield n\n    return n", "a yield in an assert": "    assert n > 0, (yield)\n    return n",
 "a global in a dead branch": "    if 0:\n        global seen\n    seen = n\n    return seen", "an import after the return": "    return max(n, 3)\n    import max", "a del after the return": "    x = min(n, 3)\n    return x\n    del min",
 "a class after the return": "    return abs(n)\n    class abs: pass", "a def after the return": "    return abs(n)\n    def abs(): pass", "an except name": "    return abs(n)\n    try: pass\n    except E as abs: pass", "a walrus": "    return n if n > 0 else (n := 3)",
 "step 0": "    for i in range(0, n, 0): return 7\n    return 1", "step -0": "    t = 5\n    for i in range(3, 4, -0): t += 1\n    return t", "step 0 in a sum": "    return sum(i for i in range(0, n, 0))", "a step that is text": "    for i in range(0, n, 'a'): return 1\n    return 2",
 "a step by name": "    t = 0\n    for i in range(n, step=2): t += i\n    return t", "a list shifted": "    a = [n] << 2\n    return a[0] + len(a)", "a list masked": "    a = [n] & 7\n    return len(a)", "a list inverted": "    a = ~[n]\n    return 1", "an index that sees an earlier target": "    a = [0] * 40\n    n, a[1 << n] = 2, 7\n    return a[4]", "a sum in a later target": "    a = [0] * 4\n    a[0], a[sum(a)] = 1, 7\n    return a[1] + n", "a chain of targets": "    a = [0] * 40\n    n = a[1 << n] = 2\n    return a[4]",
 "a default that raises": "    xs = [3] * 2\n    return max(xs, default=100 // n)", "a default that is needed": "    xs = [3] * n\n    return min((x for x in xs if x > n), default=n * 2)", "a formula that doubles": "".join("    n = n + n // 3\n" for _ in range(30)) + "    return n",
 "a list shifted by n": "    a = [n] << n\n    return a[0]",
}
def bodies():
    for name, body in BODIES.items():
        src = f"def f(n: int) -> int:\n{body}\n"; path = pathlib.Path(D) / f"m{abs(hash(name))}.py"; path.write_text(src); space = {"__name__": "m", "seen": None}; exec(compile(src, str(path), "exec"), space); f = space["f"]
        try: g = proven(f, quiet=True)
        except Exception as e: show(False, name, f"the decorator raised {e!r}"); continue
        want = [out(f, (n,)) for n in (0, 1, 5)]; got = [out(g, (n,)) for n in (0, 1, 5)]; show(want == got, name, f"{want} {got if want != got else ''} {'proven' if g.is_proven else g.why}"[:150])
    src = "def f(range: int) -> int:\n    t = 0\n    for i in range(3): t += 1\n    return t\n"; path = pathlib.Path(D) / "mr.py"; path.write_text(src); space = {}; exec(compile(src, str(path), "exec"), space); show(out(space["f"], (1,)) == out(proven(space["f"], quiet=True), (1,)), "a parameter called range")

def abs(x): return 0
@proven(quiet=True)
def inside(xs: list[int]) -> bool: return any(abs(x) > 2 for x in xs)
@proven(strict=True, quiet=True)
def later(n: int) -> int: return min(n, 3)
def names():
    global min
    show(inside([5]) is False, "a builtin redefined before, used in a generator"); show(later(1) == 1, "min as it should be")
    min = lambda a, b: 99
    show(later(1) == 99, "min redefined afterwards"); del min; show(later(1) == 1, "and put back")

with tempfile.TemporaryDirectory() as D: bodies(); names()
print(bad, "bad"); sys.exit(bool(bad))
