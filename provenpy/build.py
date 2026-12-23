# Copyright 2026 Abdelrahman Teima, https://github.com/UnknownHacker1/proven-py
# SPDX-License-Identifier: Apache-2.0
"""Prove, compile and load one function. Linux x86-64 only, as Rattle is."""
import ctypes, hashlib, os, pathlib, re, shutil, subprocess, sys, sysconfig, tempfile, time
from . import translate as tr

HERE = pathlib.Path(__file__).parent
VERSION = "1"

ALLOCATOR = "#[global_allocator]\nstatic ALLOCATOR: std::alloc::Heap = std::alloc::Heap;\n\n"

LIBRARY = "core os access heap global alloc std".split()

MISS = object()                                     # the native code's "ask Python"

class ProofFailed(Exception): pass

def toolchain():
    for p in (os.environ.get("RATTLE_HOME"), "~/rattle/tool/rattle-x86_64-linux", "~/.rattle/rattle-x86_64-linux"):
        if p and (pathlib.Path(p).expanduser() / "bin/rattle").exists(): return pathlib.Path(p).expanduser()
    raise FileNotFoundError("Rattle not found: set RATTLE_HOME to its folder")

def cache_dir():
    d = pathlib.Path(os.environ.get("PROVENPY_CACHE", "~/.cache/provenpy")).expanduser(); d.mkdir(parents=True, exist_ok=True); return d

def run(args, cwd=None):
    """Run a step. A proof that grows too big is stopped, so that it can't fill the computer's memory."""
    limit = float(os.environ.get("PROVENPY_MEMORY_GB", 2)) * 2**30; page = os.sysconf("SC_PAGE_SIZE")
    with tempfile.TemporaryFile("w+", encoding="utf8", errors="replace") as out:
        p = subprocess.Popen([str(a) for a in args], cwd=cwd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
        try:
            while True:
                try: p.wait(.05); break
                except subprocess.TimeoutExpired: pass
                try: used = int(pathlib.Path(f"/proc/{p.pid}/statm").read_text().split()[1]) * page
                except (OSError, IndexError): continue
                if used > limit: raise ProofFailed(f"it needs more than {limit / 2**30:g} GB of memory (PROVENPY_MEMORY_GB)")
        finally:
            if p.poll() is None: p.kill(); p.wait()
        out.seek(0); return p.returncode, out.read()

def step(T, W, crate, which, *extra):
    a = (T / f"toolchain/steps/{which}.args").read_text().splitlines()
    a = [x.replace("@NAME@", crate).replace("@OUT@", f"{W}/m").replace("@ROOT@", f"{W}/src/lib.rt") for x in a if "@EXTRA@" not in x]
    return run([T / "bin/rattle", *a, *extra], cwd=T / "toolchain/root")

def theorem(T, W, crate):
    return step(T, W, crate, "theorem", "--antt", f"Lib.antt={W}/proofs/Lib.antt", "--antt", f"Invariants.antt={W}/proofs/Invariants.antt", "--spec", f"Lib.antt={W}/specs/Lib.antt")

def typing(T, W, crate):
    """Check the types of what was proved. Rattle says a library isn't proved without this, and only its Bazel rules run it by themselves."""
    a = [x for x in (T / "toolchain/steps/theorem.args").read_text().splitlines() if x]; args = []
    while a:
        x = a.pop(0)
        if x == "--interface": a.pop(0)
        elif x not in ("@EXTRA@", "--untracked", "@ROOT@"): args.append(x.replace("@NAME@", crate).replace("@OUT@.theorem", f"{W}/m.typing"))
    return run([T / "bin/rattle", "typing", *args[1:], W / "m.theorem"], cwd=T / "toolchain/root")

def write(W, t, code, spec, inv):
    for d in ("src", "specs", "proofs"): (W / d).mkdir(parents=True, exist_ok=True)
    head, *parts = re.split(r"(?m)(?<=^\n)(?=#\[inline|#\[total)", (HERE / "runtime.rt").read_text(encoding="utf8"))
    of = {re.search(r"fn (\w+)", p)[1]: p for p in parts}
    t.helpers = [h for h in tr.HELPERS if re.search(rf"(= |!){h}\(", code)]     # only the operations this function uses
    rt = head + (ALLOCATOR if "repeated" in t.helpers else "") + "".join(of[h] for h in t.helpers) + "\n"
    (W / "src/lib.rt").write_text(rt + code + "\n", encoding="utf8")
    (W / "specs/Lib.antt").write_text((HERE / "semantics.antt").read_text(encoding="utf8") + spec + "\n", encoding="utf8")
    head = "from RattleGenerated.Prelude use ThisTarget, Bool, List, Option, ℕ, ℤ, pos, ◌≡◌\nmod invariants ⦃this_target : ThisTarget⦄ where\n"
    if inv: head += f"from Rattle.{t.name}.crate.given use {t.name}-given\nfrom Rattle.{t.name}.specs use {', '.join('Eq' + k for k in t.names)}\n{inv}\n"
    (W / "proofs/Invariants.antt").write_text(head, encoding="utf8")
    (W / "proofs/Lib.antt").write_text("from native.List use replicate\nfrom Rattle.core.specs.Lemmas.Unsafe.Elements use at_front\npub ruleset default_tactic = (at_front)\n", encoding="utf8")
    return rt.count("\n") + 4                       # lines before the function's first statement

def prove(T, W, t, code, spec, inv):
    offset = write(W, t, code, spec, inv); crate = t.name
    c, log = step(T, W, crate, "bodies")
    if c: raise ProofFailed(log)
    c, log = theorem(T, W, crate)                   # which goals does this code owe?
    (W / "goals.log").write_text(log)
    owed = {n: re.findall(r"^    goal (\S+), line (\d+)", part, re.M) for n, part in re.findall(r"error: `(\w+)` has goals(.*?)(?=^error|\Z)", log, re.S | re.M)}
    goals = [(g, int(l)) for g, l in owed.get(crate, [])]; entry = [g for g, _ in owed.get("provenpy_entry", [])]
    (W / "proofs/Lib.antt").write_text(tr.proofs(t, crate, goals, entry, offset), encoding="utf8")
    c, log = theorem(T, W, crate)
    (W / "proof.log").write_text(log)
    if c: raise ProofFailed(log)
    c, log = typing(T, W, crate)
    if c or not (W / "m.typing").exists(): raise ProofFailed(log or "the type check wrote nothing")
    return len(goals)

def compile_(T, W, t, whole=True):
    """`whole` compiles the function together with Rattle's library, so that calls into it can be inlined."""
    L = T / "lib"; crate = t.name; R = T / "bin/rattle"; B = T / "toolchain/root/bazel-out/k8-fastbuild/bin/library"
    deps = [L / f"{x}.rto" for x in LIBRARY]
    below = ["--whole-program", *[B / x / f"{x}.rtb" for x in LIBRARY], W / "m.rtb"] if whole else [W / "m.rtb", *[L / f"{x}.rtg" for x in LIBRARY]]
    for a in ([R, "object", "-O3", "--crate-name", crate, "--output", W / "m.rto", *below],
              [R, "imports", "--crate-name", crate, "--output", W / "i.o", *deps, W / "m.rto"],
              ["gcc", "-shared", "-Wl,-z,nodelete", W / "i.o", "-o", W / "image.so"],
              [R, "link", "--unproved", "--crate-name", crate, "--output", W / "native.so", "--image", W / "image.so", *([] if whole else deps), W / "m.rto"],
              ["gcc", "-O2", "-shared", "-fPIC", "-Wall", "-Werror", f"-DKINDS=\"{''.join('l' if k == tr.LIST else 'i' for _, k in t.params)}\"", f"-DPYMINOR={sys.version_info[1]}", f"-DBOOL={int(t.ret == tr.BOOL)}", f"-DNPARAMS={len(t.params)}", glue(W, t), "-o", W / "glue.so"]):
        c, log = run(a)
        if c: raise RuntimeError(log)

def glue(W, t):
    """The bridge in C: it checks types, unpacks lists, calls the proved entry, and packs the answer."""
    decl, call, conv, free = [], [], [], []
    for i, (_, k) in enumerate(t.params):
        if k == tr.LIST:
            decl.append("const long long*, size_t"); call.append(f"b{i}.p, b{i}.n")
            conv.append(f"    struct block b{i}; if (!unpack(args[{i}], &b{i}, {int(t.params[i][0] in t.scanned)})) goto out{i};"); free.append((i, f"    release(&b{i});"))
        else:
            decl.append("long long"); call.append(f"v{i}"); conv.append(f"    long long v{i}; if (!number(args[{i}], &v{i})) goto out{i};"); free.append((i, ""))
    body = "\n".join(conv); tail = "".join(f"{f}\nout{i}:;\n" for i, f in reversed(free))
    src = (HERE / "glue.c").read_text(encoding="utf8").replace("/*DECL*/", ", ".join(decl + ["long long*"])).replace("/*CONVERT*/", body).replace("/*CALL*/", ", ".join(call + ["&out"])).replace("/*RELEASE*/", tail)
    p = W / "glue.c"; p.write_text(src); return p

def key(src):
    h = hashlib.sha256((VERSION + src).encode())
    for f in ("translate.py", "build.py", "runtime.rt", "semantics.antt", "glue.c"): h.update((HERE / f).read_bytes())
    h.update(str(toolchain()).encode()); h.update(sys.version.encode()); return h.hexdigest()[:24]

def build(src, name, log=lambda s: None):
    """-> the folder with native.so, glue.so, and everything a reader needs to check the claim"""
    t, code, spec, inv = tr.translate(src, name)
    out = cache_dir() / f"{t.name}-{key(src)}"
    if (out / "ok").exists(): return out, t, None
    T = toolchain(); W = pathlib.Path(tempfile.mkdtemp(prefix=".work-", dir=cache_dir())); s = time.time()
    try:
        n = prove(T, W, t, code, spec, inv); compile_(T, W, t)
        (W / "function.py").write_text(src); (W / "ok").write_text(f"{n} goals\n")
        try: W.rename(out)
        except OSError: pass                        # another process finished first
    except BaseException:
        if os.environ.get("PROVENPY_KEEP"): log(f"kept {W}")
        else: shutil.rmtree(W, ignore_errors=True)
        raise
    return out, t, time.time() - s

def load(folder):
    if sysconfig.get_config_var("Py_GIL_DISABLED"): raise RuntimeError("a Python without the GIL is not supported")
    native = ctypes.CDLL(str(folder / "native.so")); g = ctypes.PyDLL(str(folder / "glue.so"))
    g.make.restype = ctypes.py_object; g.make.argtypes = [ctypes.c_void_p, ctypes.py_object]
    return g.make(ctypes.cast(native.provenpy_entry, ctypes.c_void_p), MISS), (native, g)
