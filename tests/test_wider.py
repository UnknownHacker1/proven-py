"""The wider language: defaults, raise, assert, isinstance, shifts, masks, powers, `in`, swaps, x if c else y. Every answer must be Python's."""
import concurrent.futures as cf, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from provenpy import proven
todo = []
def case(f): todo.append(f); return f
@case
def shifts(a: int, b: int) -> int: return (a << 3) + (b >> 2) - (a & 7) + (15 & b) - (a & 0)
@case
def inverted(a: int, b: int) -> int: return ~a + ~(b << 1)
@case
def powers(a: int, b: int) -> int: return a ** 3 - b ** 2 + a ** 0 + a ** 1 + 2 ** 10 - 10 ** 3
@case
def minus_power(a: int, b: int) -> int: return -a ** 2 + (-a) ** 2 + (a - b) ** 2
@case
def guarded(a: int, b: int = 3) -> int:
    if not isinstance(a, int): raise TypeError("no")
    if isinstance(b, (float, str)) or a < 0: raise ValueError("negative")
    assert b != 5, "five"
    return a * b
@case
def asserts(a: int, b: int) -> int:
    assert a > 0 and b > 0
    while b: a, b = b, a % b
    return a
@case
def members(a: int, b: int) -> bool:
    if a in (2, 3, 5) or b not in [1, -1, 0]: return True
    return a in {7}
@case
def ternary(a: int, b: int) -> int:
    x = a if a > b else b if b > 0 else -1
    return x + (1 if x % 2 == 0 else 2)
@case
def two_names(a: int, b: int) -> int:
    x = y = a + 1
    x += b
    return x * 10 + y
@case
def divided(a: int, b: int) -> int:
    q, r = divmod(a, b)
    return q * 1000 + r
@case
def none_sometimes(a: int, b: int) -> int:
    for i in range(10):
        if i * i == a: return i
        if i == b: return None
    return -1
@case
def swaps(a: int, b: int) -> int:
    t = [0] * 6
    for i in range(6): t[i] = (a * i + b) % 17
    for i in range(6):
        for j in range(5 - i):
            if t[j] > t[j + 1]: t[j], t[j + 1] = t[j + 1], t[j]
    s = 0
    for v in t: s = s * 20 + v
    return s
@case
def order(a: int, b: int) -> int:
    t = [0] * 4
    i = 1
    i, t[i] = 2, 9                   # the subscript is read after i has changed
    t[3], i = i, 0
    return t[0] + 10 * t[1] + 100 * t[2] + 1000 * t[3] + 10000 * i
@case
def defaults(a: int, b: int = 7) -> int: return a * 100 + b
class I(int): pass
R = random.Random(5); E = [0, 1, -1, 2, 3, 5, 7, 8, -7, -8, 9, 16, 81, 2**31, -2**31, 2**62, 2**63 - 1, -2**63, 2**63, 2**80, True, False, 1.5, "a", None, I(4)]
def outcome(f, a):
    try: r = f(*a); return type(r), r
    except Exception as e: return type(e), str(e)
def empty(xs: list[int]) -> int:
    if not xs: raise ValueError("empty")
    return 5 if xs and len(xs) > 2 else 1
def shadow(a: int, isinstance: int) -> int: return a + isinstance
with cf.ThreadPoolExecutor(4) as ex: ps = list(ex.map(lambda f: proven(f, quiet=True), todo + [empty, shadow]))
bad = n = nat = 0
for f, p in zip(todo, ps):
    if not p.is_proven: bad += 1; print("NOT PROVED", f.__name__, p.why[:300]); continue
    calls = [(x, y) for x in E for y in E] + [(R.randint(-99, 99), R.randint(-99, 99)) for _ in range(3000)] + [(R.randint(-2**63, 2**63), R.randint(-2**40, 2**40)) for _ in range(500)] + [(x,) for x in E] + [(), (1, 2, 3)]
    for a in calls:
        n += 1; nat += len(a) == 2 and p.native(*a) is not p.miss
        if outcome(f, a) != outcome(p, a): bad += 1; print("WRONG", f.__name__, a, outcome(f, a), outcome(p, a)); break
for xs in ([], [1], [1, 2, 3], (), "", None, [1.5]):
    n += 1; bad += outcome(empty, (xs,)) != outcome(ps[-2], (xs,))
g = ps[todo.index(defaults)]; g.python.__defaults__ = (8,); assert g(1) == 108, "a changed default is used"
print(f"{n:,} calls, {nat:,} answered natively, {bad} wrong or not proved"); sys.exit(bool(bad))
