import json, pathlib
d = pathlib.Path(__file__).parent; r = json.loads((d.parent / "bench/results.json").read_text()); b = json.loads((d / "breaks.json").read_text())
e = next(x for x in r if x["name"] == "edit_distance"); X = int(e["python_ms"] / e["ours_ms"])
f = lambda v: f"{v:.3g}" if v < 100 else f"{v:.0f}"
def row(x):
    s = x["python_ms"] / x["ours_ms"]; return f"<tr><td>{x['name']}</td><td>{x['compared']:,}</td><td>{f(x['python_ms'])}</td><td>{f(x['ours_ms'])}</td><td>{'left to Python' if x['name'] == 'binary_search' else f'{s:.1f}×' if s < 10 else f'{int(s)}×'}</td></tr>"
assert all(x["wrong"] == 0 for x in r) and len(r) == 20 and not any(s["accepted"] for s in b["sites"])
h = (d / "template.html").read_text(encoding="utf8")
for k, v in dict(X=X, SLOW=f"{5200 / e['python_ms']:.0f}", PY=f(e["python_ms"]), OURS=f(e["ours_ms"]), CMP=f"{sum(x['compared'] for x in r):,}", NAT=f"{sum(x['native'] for x in r):,}", ROWS="".join(row(x) for x in sorted(r, key=lambda x: -x["python_ms"] / x["ours_ms"])), DATA=json.dumps(b).replace("</", "<\\/")).items(): h = h.replace(f"__{k}__", str(v))
(d / "index.html").write_text(h, encoding="utf8"); print(X, sum(x["compared"] for x in r))
