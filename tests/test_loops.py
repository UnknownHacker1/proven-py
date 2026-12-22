"""Operations that become loops: x >> k, x ** k, max(xs), any(...), v in xs, ... Every answer must be Python's, errors included."""
import concurrent.futures as cf, math, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from provenpy import proven
todo = []
def case(f): todo.append(f); return f
@case
def shr(xs: list[int], a: int, b: int) -> int: return a >> b
@case
def shl(xs: list[int], a: int, b: int) -> int: return a << b
@case
def shift_far(xs: list[int], a: int, b: int) -> int: return (a >> 64) + (b >> 100)
@case
def power(xs: list[int], a: int, b: int) -> int: return a ** b
@case
def power_mod(xs: list[int], a: int, b: int) -> int: return pow(a, b, 97) + pow(3, abs(b), a)
@case
def bits(xs: list[int], a: int, b: int) -> int: return a.bit_length() * 100 + (a - b).bit_length()
@case
def gcds(xs: list[int], a: int, b: int) -> int: return math.gcd(a, b) + math.gcd(a, 12)
@case
def biggest(xs: list[int], a: int, b: int) -> int: return max(xs)
@case
def smallest(xs: list[int], a: int, b: int) -> int: return min(xs, default=a) - b
@case
def spread(xs: list[int], a: int, b: int) -> int: return max(xs) - min(xs)
@case
def total(xs: list[int], a: int, b: int) -> int: return sum(xs) + sum(xs, a)
@case
def group_max(xs: list[int], a: int, b: int) -> int: return max(x for x in xs if x % 3 == b % 3)
@case
def group_max_or(xs: list[int], a: int, b: int) -> int: return max((x * x for x in xs if x > a), default=-1)
@case
def bucket(xs: list[int], a: int, b: int) -> int: return sum(1 for x in xs if a <= x < b)
@case
def dotted(xs: list[int], a: int, b: int) -> int: return sum(xs[i] * (i + a) for i in range(len(xs)))
@case
def has(xs: list[int], a: int, b: int) -> bool: return a in xs
@case
def hasnt(xs: list[int], a: int, b: int) -> bool: return a not in xs and b in xs
@case
def counted(xs: list[int], a: int, b: int) -> int: return xs.count(a) * 10 + xs.count(0)
@case
def prime(xs: list[int], a: int, b: int) -> bool: return a > 1 and a < 5000 and all(a % d for d in range(2, a))
@case
def any_big(xs: list[int], a: int, b: int) -> bool: return any(x > a for x in xs) or any(xs)
@case
def guarded(xs: list[int], a: int, b: int) -> int:
    if xs and max(xs) > a: return 1
    elif not xs or min(xs) < b: return 2
    return 3
@case
def in_while(xs: list[int], a: int, b: int) -> int:
    n = 0
    while (abs(a) >> n) > 5:
        n += 1
        if n % 7 == 6: continue
        if n > 40: break
    return n
@case
def in_for(xs: list[int], a: int, b: int) -> int:
    r = 0
    for i in range(max(xs) % 9):
        r += (a >> i) & 1
        if r in xs: r += 2
    return r
@case
def either(xs: list[int], a: int, b: int) -> int:
    y = max(xs) if len(xs) > 2 else a
    y <<= 2 if b > 0 else b % 3
    return y if y % 2 else sum(xs)
@case
def nested(xs: list[int], a: int, b: int) -> int: return sum(max(x >> (b % 5), a % 7) for x in xs) + max(sum(y for y in xs if y < x) for x in xs)
@case
def same_name(xs: list[int], a: int, b: int) -> int:
    x = 5
    y = sum(x for x in xs)
    return x * y + a
@case
def stored(xs: list[int], a: int, b: int) -> int:
    t = [0] * 8
    for x in xs: t[x >> 1 & 7] += 1 << (x % 4)
    return max(t) * 100 + sum(t) + t.count(0)
@case
def early(xs: list[int], a: int, b: int) -> bool: return any(b % x == 0 for x in xs)
def boolean(a): return a
if __name__ == "__main__":
    with cf.ThreadPoolExecutor(5) as ex: ps = list(ex.map(lambda f: proven(f, quiet=True), todo))
    R = random.Random(4); bad = n = nat = 0
    def out(f, a):
        try: r = f(list(a[0]), *a[1:]); return type(r), r
        except Exception as e: return type(e), str(e)
    E = [0, 1, -1, 2, 3, 5, 31, 32, 62, 63, 64, 65, 70, 128, -64, 2**31, 2**62, 2**63 - 1, -2**63, 2**63, 2**70]
    for f, p in zip(todo, ps):
        if not p.is_proven: bad += 1; print("NOT PROVED", f.__name__, p.why); continue
        w = q = 0
        for _ in range(4000):
            v = lambda: R.choice(E) if R.random() < .25 else R.randint(-70, 70) if R.random() < .8 else R.randint(-10**12, 10**12)
            a = ([v() if R.random() < .3 else R.randint(-9, 9) for _ in range(R.randint(0, 6))], v(), v())
            if f.__name__ in ("shl", "power") and abs(a[2]) > 3000: a = (a[0], a[1], R.randint(-3, 200))      # Python itself would run out of memory
            if f.__name__ == "power_mod" and abs(a[2]) > 2**64: continue
            x, y = out(f, a), out(p, a); n += 1; q += p.native(*a) is not p.miss
            if x != y: w += 1; w == 1 and print("WRONG", f.__name__, a, x, y)
        bad += w; nat += q; print(f"{f.__name__:13} {q:5} of 4000 answered natively" + (f", {w} WRONG" if w else ""))
    print(f"{sum(p.is_proven for p in ps)} of {len(ps)} proved, {n} calls, {nat} native, {bad} bad"); sys.exit(bool(bad))
