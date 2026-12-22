"""Draw the pictures from the recorded results.  usage (Windows, with Edge): pictures.py TEMP_FOLDER [NAME ...]"""
import html, json, pathlib, subprocess, sys, time
d = pathlib.Path(__file__).parent.resolve(); r = json.loads((d.parent / "bench/results.json").read_text()); b = json.loads((d / "breaks.json").read_text())
sp = {x["name"]: x["python_ms"] / x["ours_ms"] for x in r}; X = int(sp["edit_distance"]); e = html.escape; src = b["src"]
assert len(r) == 20 and all(x["wrong"] == 0 for x in r) and not any(s["accepted"] for s in b["sites"])
s = next(s for s in b["sites"] if s["old"] == "min"); cut = e(src[:s["at"]]) + "<b class=bad>max</b>" + e(src[s["at"] + 3:])
bars = "".join(f"<div class=r><span>{n}</span><i style='width:{v / X * 560:.0f}px'></i><em>{'no gain' if n == 'binary_search' else f'{int(v)}x' if v >= 10 else f'{v:.1f}x'}</em></div>" for n, v in sorted(sp.items(), key=lambda t: -t[1]))
css = """*{box-sizing:border-box}body{margin:0;width:1080px;height:1350px;overflow:hidden;background:#dfe9f1;color:#0d2438;font:34px/1.4 'Segoe UI';padding:64px 64px 0}
h1{font:600 84px/1.03 'Segoe UI Variable Display','Segoe UI';letter-spacing:-.03em;margin:0 0 36px}p{margin:0 0 20px}
pre{margin:0 0 36px;background:#f8fbfd;padding:26px 30px;border-radius:5px;font:24.5px/1.42 'Cascadia Code',Consolas;font-variant-ligatures:none}mark{background:#ffd94a;padding:2px 8px;margin-left:-8px;color:inherit;font-weight:600}.bad{background:#a8201a;color:#fff;padding:1px 8px;border-radius:3px}
.l{display:flex;justify-content:space-between;font-weight:600;margin-bottom:8px}.bar{height:34px;background:#2b6596;margin-bottom:22px}.g{display:grid;grid-template-columns:repeat(46,1fr);gap:4px}.g i{aspect-ratio:1;background:#ffd94a;outline:1px solid #d9b21f}
.no{font:600 84px/1 'Segoe UI Variable Display','Segoe UI';letter-spacing:-.03em;color:#a8201a;margin:0 0 18px}
.r{display:flex;align-items:center;height:42px;font-size:26px}.r span{width:262px;font:22px 'Cascadia Code',Consolas}.r i{height:25px;background:#2b6596;margin-right:12px}.r:first-of-type i{background:#ffd94a;outline:1px solid #d9b21f}.r em{font-style:normal;font-weight:600}
h3{font:600 46px/1.15 'Segoe UI Variable Display','Segoe UI';letter-spacing:-.015em;margin:44px 0 8px}"""
total = sum(x["compared"] for x in r)
P = {"1-faster": f"<h1>One word made this Python {X} times faster</h1><pre><mark>@proven</mark>\n{e(src)}</pre><div class=l><span>Plain Python</span><span>1 run</span></div><div class=bar></div><div class=l><span>With @proven, in the same time</span><span>{X} runs</span></div><div class=g>{'<i></i>' * X}</div>",
"2-refused": f"<h1>Then I tried to sneak a bug into the fast version</h1><pre>{cut}</pre><div class=no>Refused</div><p>I changed min to max. The fast version now has to be proved to match the original Python. It couldn't be, so it never got built.</p><p><b>I tried 23 one-symbol changes. All 23 were refused.</b></p>",
"3-twenty": f"<h1>20 functions, picked before I built it</h1><p>All 20 were proved. In about {total / 1e6:.0f} million random calls compared with real Python, 0 answers were different.</p><div style='margin-top:30px'>{bars}</div>",
"4-honest": "<style>body{font-size:42px}h1{font-size:104px}h3{font-size:58px;margin-top:54px}</style><h1>What it can't do yet</h1><h3>Only whole numbers and lists of them</h3><p>No text, decimals or dictionaries yet.</p><h3>The proof has edges</h3><p>The part that reads your Python, and the last step to machine code, are tested but not proved.</p><h3>If it can't prove it, you lose nothing</h3><p>Your function stays normal Python and tells you why.</p><h3>It's early</h3><p>It runs on Linux, on Rattle, a research language Anthropic released in December 2026. I built it with Claude Code.</p>"}
edge = next(p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if pathlib.Path(p).exists())
F = 1
for i in range(1, 22): F *= i
W = (F + 2**63) % 2**64 - 2**63  # what 64 bits leave; bench/versus_numba.py shows Numba giving it
P["card"] = f"""<style>body{{width:1200px;height:630px;background:#fff;color:#222;padding:52px 70px 0;font:38px/1.4 Georgia,serif}}h1{{font:bold 56px/1.15 Georgia,serif;letter-spacing:0;margin:0 0 30px}}
.t{{border-top:1px solid #ddd;padding:17px 0 15px;display:flex;justify-content:space-between}}.t b{{font:42px Consolas,monospace}}.x b{{background:#fbd9d7;border-bottom:4px solid #b3261e;padding:0 6px;margin-right:-6px}}</style>
<h1>A Python to machine code translator that has to prove its work</h1><p style="margin:0 0 22px">Multiply every number from 1 to 21:</p>
<div class=t><span>Normal Python</span><b>{F}</b></div><div class="t x"><span>Numba</span><b>{W}</b></div><div class=t><span>@proven</span><b>{F}</b></div>"""
if len(sys.argv) > 2: P = {n: P[n] for n in sys.argv[2:]}
tmp = pathlib.Path(sys.argv[1])
for n, body in P.items():
    f = tmp / f"{n}.html"; f.write_text(f"<!DOCTYPE html><meta charset=utf-8><style>{css}</style><body>{body}", encoding="utf8")
    out = d / 'pictures' / (n + '.png'); out.unlink(missing_ok=True)
    subprocess.run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp / ('edge-' + n)}", "--window-size=" + ("1200,630" if n == "card" else "1080,1350"), f"--screenshot={d / 'pictures' / (n + '.png')}", f.as_uri()], stderr=subprocess.DEVNULL, timeout=60)
    end = time.time() + 20
    while not (out.exists() and out.stat().st_size): time.sleep(.2); assert time.time() < end, n
    time.sleep(.5)
