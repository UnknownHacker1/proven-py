"""Change one thing in the fast version of a proved function, leave the claim alone, and ask the prover again."""
import pathlib, re, shutil, sys, tempfile
from provenpy import translate
import provenpy.build
build = sys.modules["provenpy.build"]

def fast_code(fn):
    """The Rattle code that a proved function runs"""
    return translate.translate((fn.folder / "function.py").read_text(), fn.__name__)[1].split("\n#[unsafe")[0].strip()

def tamper(fn, old, new):
    t, code, spec, inv = translate.translate((fn.folder / "function.py").read_text(), fn.__name__)
    if old not in code: raise ValueError(f"{old!r} isn't in the fast code")
    T = build.toolchain(); W = pathlib.Path(tempfile.mkdtemp())
    try:
        build.prove(T, W, t, code, spec, inv)                                   # the honest version passes
        lib = W / "src/lib.rt"; lib.write_text(lib.read_text(encoding="utf8").replace(code, code.replace(old, new, 1)), encoding="utf8")
        status, log = build.step(T, W, t.name, "bodies")
        if status: print("That isn't valid code, so it never got to the proof:\n" + log[:600]); return
        status, log = build.theorem(T, W, t.name)
        print("REFUSED. The proof no longer works:\n" + re.search(r"error: .*", log)[0][:300] if status else "Accepted: this change can't alter any answer.")
    finally: shutil.rmtree(W, ignore_errors=True)
