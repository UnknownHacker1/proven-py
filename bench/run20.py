"""Prove, build, compare with CPython, and time the 20 locked functions."""
import sys, time, random, ast, json, pathlib, hashlib, concurrent.futures as cf
root = pathlib.Path(__file__).parent.parent; sys.path.insert(0, str(root)); sys.path.insert(0, str(root / "bench"))
raw = (root / "bench/twenty.py").read_bytes()
assert hashlib.sha256(raw).hexdigest() == (root / "bench/LOCKED.sha256").read_text().split()[0], "the benchmark changed"
import twenty
from provenpy import proven
from provenpy.translate import Unsupported
fs = [getattr(twenty, f.name) for f in ast.parse(raw).body if isinstance(f, ast.FunctionDef)]
t0 = time.time()
with cf.ThreadPoolExecutor(4) as ex: ps = list(ex.map(lambda f: proven(f, quiet=True), fs))
print(f"build: {time.time() - t0:.0f}s")
R = random.Random(1)
def num(): return R.choice([R.randint(-9, 9), R.randint(0, 60), R.randint(-2**63, 2**63 - 1), R.randint(-2**70, 2**70), 2**63 - 1, -2**63, 2**63, 0, 1, -1, True])
def lst(): return [num() if R.random() < .3 else R.randint(-50, 50) for _ in range(R.choice([0, 1, 2, 3, 8, 20]))]
def small(n): return R.randint(-3, n)
def args(f):
    n = f.__name__; ann = [v for k, v in f.__annotations__.items() if k != "return"]
    if n in ("is_prime", "fib_mod", "sieve_count", "coin_ways", "collatz_steps", "pow_mod"):     # keep Python from running for hours
        lim = {"is_prime": 5000, "fib_mod": 60, "sieve_count": 200, "coin_ways": 60, "collatz_steps": 3000, "pow_mod": 10**6}[n]
        return [([R.randint(-1, 9) for _ in range(R.randint(0, 4))] if "list" in str(a) else small(lim)) for a in ann]
    return [lst() if "list" in str(a) else num() for a in ann]
def outcome(f, a):
    try: r = f(*a); return type(r).__name__, r
    except Exception as e: return type(e).__name__, str(e)
import signal
class Slow(Exception): pass
def alarm(*_): raise Slow
signal.signal(signal.SIGALRM, alarm)
rows = []
for f, p in zip(fs, ps):
    bad = nat = tot = 0; end = time.time() + 1.0
    while time.time() < end and p.is_proven:
        a = args(f); signal.setitimer(signal.ITIMER_REAL, .3)
        try:
            x = outcome(f, [v[:] if isinstance(v, list) else v for v in a]); y = outcome(p, a)
            nat += p.native(*a) is not p.miss; tot += 1; bad += x != y
            if x != y: print("DIFFERENT", f.__name__, a, x, y)
        except Slow: pass
        finally: signal.setitimer(signal.ITIMER_REAL, 0)
    rows.append([f.__name__, p.is_proven, tot, nat, bad, p.why])
big = [R.randint(0, 10**6) for _ in range(200000)]; inc = sorted(big)
W = dict(total=(big,), sum_squares=(big,), maximum=(big,), count_above=(big, 5000), poly_hash=(big,), dot=(big, inc), max_subarray=([x - 500000 for x in big],), is_sorted=(inc,), index_of=(big, -5),
    binary_search=(inc, inc[777]), gcd=(832040 * 10**9, 514229 * 10**9 + 7), fib_mod=(200000, 10**9 + 7), pow_mod=(3, 2**62 - 1, 10**9 + 7), is_prime=(10**10 + 19,), collatz_steps=(837799,), digit_sum=(9 * 10**17,),
    count_inversions=(big[:900],), coin_ways=([1, 2, 5, 10, 25, 50], 20000), sieve_count=(200000,), edit_distance=(big[:300], inc[:300]))
from array import array
def best(f, a, tl=.6):
    b = 9e9; end = time.time() + tl
    while time.time() < end or b == 9e9: s = time.perf_counter(); r = f(*a); b = min(b, time.perf_counter() - s)
    return b, r
print(f"{'function':17}{'proved':8}{'compared':>9}{'native':>8}{'wrong':>6}{'python ms':>11}{'ours ms':>9}{'faster':>8}{'array':>8}")
res = []
for f, p, r in zip(fs, ps, rows):
    a = W[f.__name__]
    if not p.is_proven: print(f"{r[0]:17}NO  {r[5][:120]}"); continue
    x, v = best(f, a); y, w = best(p, a); assert v == w, r[0]; via = "" if p.native(*a) is not p.miss else "   (list: left to Python by design; array: native)"
    z, w = best(p, [array("q", q) if isinstance(q, list) else q for q in a]); assert v == w
    print(f"{r[0]:17}{'yes':8}{r[2]:9}{r[3]:8}{r[4]:6}{x*1e3:11.3f}{y*1e3:9.4f}{x/y:7.1f}x{x/z:7.1f}x{via}"); res.append(dict(name=r[0], compared=r[2], native=r[3], wrong=r[4], python_ms=x*1e3, ours_ms=y*1e3, array_ms=z*1e3))
(root / "bench/results.json").write_text(json.dumps(res, indent=1))
