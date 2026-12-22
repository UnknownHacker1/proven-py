"""Record what the prover says when one symbol of the fast version changes and the claim stays the same."""
import ast, concurrent.futures as cf, itertools, json, pathlib, re, shutil, sys, tempfile, time, signal
root = pathlib.Path(__file__).parent.parent; sys.path.insert(0, str(root))
import provenpy.build; b = sys.modules["provenpy.build"]; T = b.toolchain()
whole = (root / "bench/twenty.py").read_text(); f = next(x for x in ast.parse(whole).body if getattr(x, "name", "") == "edit_distance"); src = ast.get_source_segment(whole, f)
t0, code0, spec, inv = b.tr.translate(src, "edit_distance")
ALT = {"+": "-", "-": "+", "<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "==", "min": "max", "max": "min", "0": "1", "1": "2"}
sites = [(m.start(), m[0]) for m in re.finditer(r"(?<![\w>-])(min|max|0|1)(?!\w)|(?<= )(\+|-|<=|>=|==|!=|<|>)(?= )", src) if m.start() > src.index("\n") and "->" not in src[m.start()-1:m.start()+2]]
def run(s, a):
    e = {}; exec("from __future__ import annotations\n" + s, e)
    try: return repr(e["edit_distance"](*[list(x) for x in a]))
    except Exception as x: return type(x).__name__
tests = [(x, y) for n in range(4) for m in range(4) for x in itertools.product([1, 2], repeat=n) for y in itertools.product([1, 2], repeat=m)]
def one(site):
    at, old = site; new = ALT[old]; s = src[:at] + new + src[at+len(old):]; t, code, _, _ = b.tr.translate(s, "edit_distance"); W = pathlib.Path(tempfile.mkdtemp()); q = time.time()
    try: b.prove(T, W, t, code, spec, inv); ok, msg = True, ""
    except b.ProofFailed as e: ok, msg = False, str(e)
    shutil.rmtree(W); diff = next(((x, y, run(src, (x, y)), run(s, (x, y))) for x, y in tests if run(src, (x, y)) != run(s, (x, y))), None)
    return dict(at=at, old=old, new=new, accepted=ok, wrong=diff, goal=(re.findall(r"^\s*\d+ \| edit_distance-(\S+) known", msg, re.M) or [""])[0], first=msg.split("\n")[0][:200], secs=round(time.time() - q, 1))
with cf.ThreadPoolExecutor(4) as ex: r = list(ex.map(one, sites))
(root / "docs/breaks.json").write_text(json.dumps(dict(src=src, sites=r), indent=1))
print(src)
for x in r: print(x["at"], x["old"], "->", x["new"], "ACCEPTED" if x["accepted"] else "refused", x["goal"], x["wrong"])
