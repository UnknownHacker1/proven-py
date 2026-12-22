"""Change the native code of each benchmark function in one place, leave the claim alone. The prover must refuse every one.  usage: test_sabotage.py PART PARTS"""
import ast, concurrent.futures as cf, json, pathlib, random, re, shutil, sys, tempfile
root = pathlib.Path(__file__).parent.parent; sys.path.insert(0, str(root))
import provenpy.build; b = sys.modules["provenpy.build"]
src = (root / "bench/twenty.py").read_text(); part, parts = int(sys.argv[1]), int(sys.argv[2]); T = b.toolchain()
fs = [(f.name, ast.get_source_segment(src, f)) for f in ast.parse(src).body if isinstance(f, ast.FunctionDef)][part::parts]
SWAP = [("add", "sub"), ("sub", "add"), ("mul", "add"), ("lt", "le"), ("le", "lt"), ("eq", "ne"), ("ne", "eq"), ("py_mod", "py_div"), ("py_div", "py_mod"), ("py_max", "py_min"), ("py_min", "py_max")]
def mutants(code, have):
    L = code.split("\n"); end = next(i for i, l in enumerate(L) if "provenpy_entry" in l)
    for i, l in enumerate(L[:end]):
        for x, y in SWAP:
            if f"= {x}(" in l and y in have: yield i, l.replace(f"= {x}(", f"= {y}(")
        m = re.search(r"= (sub|lt|le|py_mod|py_div)\((\w+), (\w+)\)", l)
        if m and m[2] != m[3]: yield i, l.replace(f"({m[2]}, {m[3]})", f"({m[3]}, {m[2]})")
        if ", 1i64)" in l: yield i, l.replace(", 1i64)", ", 2i64)")
        if ": i64 = 0i64;" in l: yield i, l.replace("0i64", "1i64")
        if "return Some(true)" in l: yield i, l.replace("true", "false")
        if re.search(r"return Some\(v_\w+\)", l): yield i, re.sub(r"Some\(\w+\)", "Some(0i64)", l)
def one(f):
    name, s = f; W = pathlib.Path(tempfile.mkdtemp()); t, code, spec, inv = b.tr.translate(s, name); b.prove(T, W, t, code, spec, inv); out = []
    whole = (W / "src/lib.rt").read_text(); head = whole[:whole.index(code)]; ms = list(mutants(code, t.helpers)); random.Random(name).shuffle(ms)
    for i, new in ms[:3]:
        L = code.split("\n"); old = L[i]; L[i] = new; (W / "src/lib.rt").write_text(head + "\n".join(L) + "\n")
        c, log = b.step(T, W, t.name, "bodies"); assert c == 0, log[:500]        # it is valid code, only wrong
        c, log = b.theorem(T, W, t.name); out.append(dict(function=name, was=old.strip(), now=new.strip(), refused=c != 0, by=re.search(r"error: .{0,140}", log)[0] if c else ""))
    shutil.rmtree(W); return out
with cf.ThreadPoolExecutor(4) as ex: r = [m for q in ex.map(one, fs) for m in q]
for m in r: print("refused " if m["refused"] else "ACCEPTED", m["function"], "|", m["was"], "=>", m["now"])
(root / f"tests/sabotage-{part}.json").write_text(json.dumps(r, indent=1)); print(f"{sum(m['refused'] for m in r)} of {len(r)} refused")
