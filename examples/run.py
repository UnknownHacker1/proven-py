"""Prove every function in functions/ and compare it with plain Python on random numbers.  usage: run.py [PART PARTS]"""
import ast, concurrent.futures as cf, importlib.util, inspect, pathlib, random, signal, sys, warnings
here = pathlib.Path(__file__).parent; sys.path.insert(0, str(here.parent)); warnings.simplefilter("ignore")
from provenpy import proven
part, parts = map(int, sys.argv[1:3]) if len(sys.argv) > 2 else (0, 1)
class Slow(BaseException): pass
def bell(*_): raise Slow
signal.signal(signal.SIGALRM, bell)
def load(p):
    s = importlib.util.spec_from_file_location("example_" + p.stem, p); m = importlib.util.module_from_spec(s); sys.modules[s.name] = m; s.loader.exec_module(m)
    f = next(v for v in vars(m).values() if inspect.isfunction(v)); return p.stem, f, proven(f, quiet=True)
def outcome(f, a):
    signal.setitimer(signal.ITIMER_REAL, .03)
    try: return f(*[list(x) if isinstance(x, list) else x for x in a])
    except Exception as e: return type(e).__name__
    finally: signal.setitimer(signal.ITIMER_REAL, 0)
with cf.ThreadPoolExecutor(3) as ex: done = list(ex.map(load, sorted((here / "functions").glob("*.py"))[part::parts]))
R = random.Random(5); n = wrong = slow = 0
for name, f, p in done:
    if not p.is_proven: print("not proved:", name, p.why); continue
    lists = ["list" in ast.unparse(a.annotation) for a in ast.parse(inspect.getsource(f)).body[0].args.args]
    for _ in range(300):
        v = lambda: R.randint(-5, 40); a = [[v() for _ in range(4)] if l else v() for l in lists]
        try: want = outcome(f, a)
        except Slow: slow += 1; continue
        n += 1; got = outcome(p, a); wrong += got != want or type(got) is not type(want)
print(f"{sum(p.is_proven for _, _, p in done)} of {len(done)} proved, {n} calls, {wrong} wrong, {slow} skipped (plain Python too slow)"); sys.exit(bool(wrong) or not all(p.is_proven for _, _, p in done))
