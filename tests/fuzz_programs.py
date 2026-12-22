"""Write random Python functions, prove and compile each, and compare every answer with CPython's.  usage: fuzz_programs.py SEED COUNT"""
import concurrent.futures as cf, importlib.util, os, pathlib, random, signal, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
tmp = pathlib.Path(tempfile.mkdtemp()); os.environ["PROVENPY_CACHE"] = str(tmp / "cache")
from provenpy import proven
seed, count = int(sys.argv[1]), int(sys.argv[2]); R = random.Random(seed)
class G:
    def __init__(s, k): s.k = k; s.n = 0; s.names = ["a", "b"]; s.frozen = set(); s.local = False; s.budget = R.randint(5, 13)
    def num(s, d=0):
        c = R.random()
        if d > 2 or c < .42: return R.choice(s.names)
        if c < .6: return str(R.choice([0, 1, 2, 3, 7, 10, -1, -5, 1000003, 2**40]))
        if c < .69 and d < 2: return R.choice([f"({s.num(2)} >> {s.num(2)})", f"({s.num(2)} << ({s.num(2)} % 70))", f"(({s.num(2)} % 2000 - 1000) ** ({s.num(2)} % 5))", f"pow({s.num(2)}, {s.num(2)} % 9, {s.num(2)})", f"({s.num(2)}).bit_length()", f"xs.count({s.num(2)})", f"{R.choice(['max','min','sum'])}(xs)", f"{R.choice(['max','min'])}(xs, default={s.num(2)})", f"{R.choice(['max','min','sum'])}(e {R.choice('+-*%')} {s.num(2)} for e in {R.choice(['xs', 'range(5)', 'range(len(xs))'])}{R.choice(['', ' if e > ' + s.num(2)])})", f"sum([e // {s.num(2)} for e in xs])"])
        if c < .72: return R.choice([f"({s.num(d+1)} << {R.randint(0,5)})", f"({s.num(d+1)} >> {R.randint(0,9)})", f"({s.num(d+1)} & {R.choice([0,1,3,255])})", f"(~{s.num(d+1)})", f"({s.num(d+1)} ** {R.randint(0,3)})", f"({s.num(d+1)} if {s.cond(2)} else {s.num(d+1)})"])
        if c < .84: return f"({s.num(d+1)} {R.choice(['+','-','*','+','-','%','//'])} {s.num(d+1)})"
        if c < .9: return f"{R.choice(['min','max'])}({s.num(d+1)}, {s.num(d+1)})"
        if c < .93: return f"abs({s.num(d+1)})"
        l = R.choice(["xs", "t"]) if s.local else "xs"
        return f"len({l})" if c < .95 else f"{l}[{R.choice(s.names + ['0', '-1'])}]"
    def cond(s, d=0):
        c = R.random()
        if d < 2 and c < .2: return f"({s.cond(d+1)} {R.choice(['and','or'])} {s.cond(d+1)})"
        if c < .24: return R.choice([f"{s.num(2)} {R.choice(['in', 'not in'])} xs", f"{R.choice(['any', 'all'])}(e {R.choice(['<', '!='])} {s.num(2)} for e in xs)", f"any({s.num(2)} % e == 1 for e in xs)", "any(xs)"])
        if c < .27: return f"not {s.cond(d+1)}"
        if c < .33: return f"{s.num(1)} < {s.num(1)} <= {s.num(1)}"
        if c < .38: return R.choice(s.names)
        if c < .43: return f"{R.choice(s.names)} {R.choice(['in','not in'])} (0, 2, -1)"
        if c < .45: return R.choice([f"isinstance({R.choice(s.names)}, (int, str))", "xs"])
        return f"{s.num(1)} {R.choice(['<','<=','>','>=','==','!='])} {s.num(1)}"
    def stmts(s, ind, loop, depth):
        out = []; keep = list(s.names)
        for _ in range(R.randint(1, 3)):
            s.budget -= 1; c = R.random(); p = "    " * ind
            free = [v for v in s.names if v not in s.frozen]
            if s.budget < 0 or c < .4 or depth > 2:
                if R.random() < .3 or not free: s.n += 1; v = f"v{s.n}"; out.append(f"{p}{v} = {s.num()}"); s.names.append(v)
                elif R.random() < .3 and len(free) > 1: x, y = R.sample(free, 2); out.append(f"{p}{x}, {y} = {s.num()}, {s.num()}")
                else: out.append(f"{p}{R.choice(free)} {R.choice(['=', '+=', '-='])} {s.num()}")
            elif c < .58:
                n = list(s.names); out.append(f"{p}if {s.cond()}:"); out += s.stmts(ind+1, loop, depth+1); s.names = list(n)
                if R.random() < .5: out.append(f"{p}else:"); out += s.stmts(ind+1, loop, depth+1); s.names = list(n)
            elif c < .82:
                s.n += 1; v = f"i{s.n}"; n = list(s.names)
                it = R.choice(["xs", f"range({R.randint(0,6)})", f"range(len(xs))", f"range({s.num(2)} % 7)", f"range({R.randint(-2,2)}, {R.randint(0,9)}, {R.choice([1,2,-1,3])})", "range(1, len(xs))"])
                out.append(f"{p}for {v} in {it}:"); s.names.append(v); out += s.stmts(ind+1, True, depth+1); s.names = list(n)
            elif c < .88:
                s.n += 1; v = f"w{s.n}"; n = list(s.names)
                out += [f"{p}{v} = {R.randint(1,6)}", f"{p}while {v} > 0{R.choice([' and ' + s.cond(2), ''])}:", f"{p}    {v} -= 1"]; s.names.append(v); s.frozen.add(v)
                out += s.stmts(ind+1, True, depth+1); s.names = n + [v]
            elif c < .93 and loop: out += [f"{p}if {s.cond()}:", f"{p}    {R.choice(['break','continue'])}"]
            elif c < .945 and s.local: out.append(f"{p}t[{s.num(2)}], t[{s.num(2)}] = {s.num(1)}, {s.num(1)}")
            elif c < .955: s.n += 1; out.append(f"{p}q{s.n}, r{s.n} = divmod({s.num(1)}, {s.num(1)})"); s.names += [f"q{s.n}", f"r{s.n}"]
            elif c < .965: out.append(R.choice([f"{p}assert {s.cond()}, 'no'", f"{p}if {s.cond()}: raise ValueError('bad')"]))
            elif c < .98 and s.local: out.append(f"{p}t[{s.num(2)}] = {s.num(1)}")
            else: out += [f"{p}if {s.cond()}:", f"{p}    return {s.num()}"]
        return out
    def make(s):
        h = [f"def f{s.k}(xs: list[int], a: int, b: int) -> int:"]
        if R.random() < .4: h.append(f"    t = [{R.choice(['0','a'])}] * {R.choice(['5','len(xs)','(b % 6)'])}"); s.local = True
        b = s.stmts(1, False, 0); return "\n".join(h + b + [f"    return {s.num()}"])
texts = [G(k).make() for k in range(count)]
f = tmp / "programs.py"; f.write_text("\n\n".join(texts)); sp = importlib.util.spec_from_file_location("programs", f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
fs = [getattr(m, f"f{k}") for k in range(count)]
with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", 4))) as ex: ps = list(ex.map(lambda q: proven(q, quiet=True), fs))
class Slow(Exception): pass
import re, resource; used = int(re.search(r"VmSize:\s+(\d+)", open("/proc/self/status").read())[1]) * 1024; resource.setrlimit(resource.RLIMIT_AS, (used + 1500 * 2**20,) * 2)       # plain Python must not fill the machine with one giant number
def alarm(*_): raise Slow
signal.signal(signal.SIGALRM, alarm)
def outcome(q, a):
    try: r = q(list(a[0]), *a[1:]); return type(r), r
    except (Slow, MemoryError): raise Slow
    except Exception as e: return type(e), str(e)
val = lambda: R.choice([R.randint(-6, 9), R.randint(-6, 9), R.randint(-1000, 1000), R.randint(-2**63, 2**63 - 1), 2**63 - 1, -2**63, 2**65])
tot = nat = wrong = 0; why = {}; loops = 0
for q, p, t in zip(fs, ps, texts):
    if not p.is_proven: w = p.why.split(":")[0] + ":" + p.why.split(":", 1)[1][:70]; why[w] = why.get(w, 0) + 1; (tmp / f"{q.__name__}.txt").write_text(t); print("--- plain:", p.why[:150]) if "Unsupported" not in p.why else None; print(t) if "Unsupported" not in p.why else None; continue
    loops += t.count("for ") + t.count("while ")
    for _ in range(300):
        a = ([val() if R.random() < .15 else R.randint(-9, 9) for _ in range(R.randint(0, 7))], val(), val())
        signal.setitimer(signal.ITIMER_REAL, .2)
        try: x, y = outcome(q, a), outcome(p, a)
        except Slow: continue
        finally: signal.setitimer(signal.ITIMER_REAL, 0)
        tot += 1; nat += p.native(*a) is not p.miss
        if x != y: wrong += 1; print("WRONG", t, a, x, y)
print(f"seed {seed}: {count} programs, {sum(p.is_proven for p in ps)} proved ({loops} loops), {tot} comparisons, {nat} answered natively, {wrong} wrong. Not proved: {why}")
