"""Things that would make @proven lie. Each must either match Python exactly or stay plain Python."""
import functools, pathlib, sys, threading
from array import array
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from provenpy import proven
import concurrent.futures as cf
P = {}; todo = []
def case(expect, *calls):
    def add(f): todo.append((f, expect, calls)); return f
    return add
class Int(int):
    def __add__(self, o): return 99
@case(True, (5, 3), (0, 3), (-7, 2), (-7, -2), (7, -2), (-2**63, 7), (2**63, 7), (7, 0), (True, 2), (1.5, 2), ("a", 2), (Int(4), 3), (3,), (1, 2, 3))
def mod_div(a: int, b: int) -> int: return a % b + a // b
@case(True, (2**62, 2**62), (-2**63, -1), (2**32, 2**32), (3, 4), (2**63 - 1, 1), (-2**63, 0))
def mixed(a: int, b: int) -> int: return a * b - (a + b)
@case(True, ([1, 2, 3], 0), ([1, 2, 3], -1), ([1, 2, 3], 3), ([1, 2, 3], -4), ([], 0), ([1, None], 1), ([1, None], 0), ((1, 2), 1), ([2**64, 1], 1), ([True], 0), (array("q", [4, 5]), 1), (array("i", [4, 5]), 1), (array("d", [4, 5]), 1), (None, 1))
def pick(xs: list[int], i: int) -> int: return xs[i]
@case(True, (0,), (1,), (5,), (-3,))
def writes(n: int) -> int:
    a = [7] * n
    for i in range(n): a[i] = a[i - 1] + i       # a[-1] is Python's last item
    s = 0
    for x in a: s += x
    return s
@case(True, (5,), (0,), (-1,))
def reassigns_counter(n: int) -> int:
    s = 0; i = 100
    for i in range(n):
        s += i; i = i * 10
    return s * 1000 + i
@case(True, (10,), (0,), (3,))
def downwards(n: int) -> int:
    s = 0
    for i in range(n, -1, -2): s = s * 3 + i
    return s
@case(True, (1, 10, 3), (1, 10, 0), (10, 1, -2), (1, 10, -1))
def stepped(a: int, b: int, c: int) -> int:
    s = 0
    for i in range(a, b, c): s += i
    return s
@case(True, ([3, 1, 0, 5, 9],), ([],), ([0],), ([9, 9],))
def breaks(xs: list[int]) -> int:
    n = 0
    for x in xs:
        if x == 0: continue
        for j in range(x):
            if j == 4: break
            n += j
        if n > 11: break
    return n
@case(True, (3, 5), (5, 3), (4, 4))
def chained(a: int, b: int) -> bool: return 1 < a < b <= 5 or not a != b and a == 4
@case(True, (7,), (1,))
def forever(n: int) -> int:
    while True:
        if n > 1000: return n
        n = n * 2
@case(True, ([1, 2],), ([],))
def bool_or_int(xs: list[int]) -> bool: return len(xs) > 1
@case(True, (-5,), (5,), (-2**63,), (0,))
def absolute(a: int) -> int: return abs(a) + abs(-a)
@case(False, (3, 5), (0, 5))
def and_number(a: int, b: int) -> int: return a and b
@case(False, ([3, 1],))
def mutates(xs: list[int]) -> int: xs[0] = 5; return xs[0]
@case(False, (3,), (0,))
def maybe_unbound(n: int) -> int:
    for i in range(n): pass
    return i
@case(False, (3,))
def implicit_none(n: int) -> int:
    if n > 5: return 1
@case(False, (2**70,))
def big_constant(n: int) -> int: return n + 2**64 + 18446744073709551616
@case(False, (3,))
def shadow(n: int) -> int:
    max = n
    return max
@case(False, (3,))
def aliases(n: int) -> int:
    a = [1] * n; b = a; b[0] = 9
    return a[0]
@case(False, (3,))
def uses_global(n: int) -> int: return n + len(todo)
@case(False, ([3, 4],))
def two_types(xs: list[int]) -> int:
    if xs[0] > 1: return True
    return 1
@case(False, (3,), (0,))
def only_raises(n: int) -> int: raise ValueError("no")
@case(True, (3,))
def default(n: int = 4) -> int: return n
def outcome(f, a):
    try: r = f(*[x[:] if isinstance(x, (list, array)) else x for x in a]); return type(r), r
    except Exception as e: return type(e), str(e)
def main():
    bad = 0
    with cf.ThreadPoolExecutor(4) as ex: ps = list(ex.map(lambda t: proven(t[0], quiet=True), todo))
    for (f, expect, calls), p in zip(todo, ps):
        diff = [(a, outcome(f, a), outcome(p, a)) for a in calls if outcome(f, a) != outcome(p, a)]
        ok = p.is_proven == expect and not diff; bad += not ok; P[f.__name__] = p
        print("ok  " if ok else "FAIL", f.__name__, "" if p.is_proven else f"(plain Python: {p.why})", diff or "")
    again = proven(todo[0][0], quiet=True); r = [again(7, 0) if False else again(9, 4), P["mod_div"](9, 4)]; assert r == [3, 3]
    for q in (again, P["mod_div"]): assert outcome(q, (2**63, 7)) == outcome(todo[0][0], (2**63, 7))       # both copies still hand over
    assert P["mod_div"](a=5, b=3) == 3
    @functools.wraps(mixed)
    def other(*a): return -1
    p = proven(other, quiet=True); assert not p.is_proven and p(1, 2) == -1
    res = []; ts = [threading.Thread(target=lambda: res.extend(P["writes"](50) for _ in range(500))) for _ in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]; assert len(res) == 4000 and len(set(res)) == 1
    import resource; f = P["pick"]; g = P["writes"]; xs = [5] * 60000
    for _ in range(200): f(xs, 1); g(20000)
    m = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    for _ in range(3000): f(xs, 1); g(2000); f([1, None], 0)
    grew = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - m; assert grew < 5000, f"leak: {grew} kB"
    print("FAILED" if bad else "all good", bad); sys.exit(bool(bad))
if __name__ == "__main__": main()
