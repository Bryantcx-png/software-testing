"""Build the Fresh sets into the app's question bank and make blind papers.

Usage: python3 build.py inject <index.html> | blind <set>
"""
import json, sys, importlib.util, re, random, pathlib

HERE = pathlib.Path(__file__).parent


def load_set(n):
    spec = importlib.util.spec_from_file_location(f"set{n}", HERE / f"set{n}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    out = []
    for i, q in enumerate(m.QS, 1):
        opts = q["opts"]
        nc = sum(1 for o in opts if o[1])
        assert nc == q.get("select", 1), (n, i, nc)
        out.append({
            "id": f"FRESH-{n}-{i:02d}", "source": f"Fresh Set {n}, Q{i}", "chapter": q["ch"],
            "lo": q["lo"], "k": q["k"], "stem": q["stem"], "stemAfter": q.get("stemAfter"),
            "table": q.get("table"),
            "options": [{"text": t, "correct": c, "why": w} for t, c, w in opts],
            "selectCount": q.get("select", 1), "lockOrder": False, "diagramConverted": False,
            "explanation": q.get("explanation", ""), "fresh": n,
        })
    return out


def check(qs):
    from collections import Counter
    ch = Counter(q["chapter"] for q in qs); k = Counter(q["k"] for q in qs)
    assert len(qs) == 40, len(qs)
    assert dict(ch) == {1: 8, 2: 6, 3: 4, 4: 11, 5: 9, 6: 2}, ch
    assert dict(k) == {"K1": 8, "K2": 24, "K3": 8}, k
    chs = [q["chapter"] for q in qs]; assert chs == sorted(chs), "not in chapter order"
    for q in qs:
        assert "</script" not in json.dumps(q).lower()


def sets_available():
    return sorted(int(p.stem[3:]) for p in HERE.glob("set*.py"))


def inject(path, only=None):
    s = open(path, encoding="utf8").read()
    tag = '<script type="application/json" id="qdata">'
    a = s.index(tag) + len(tag); b = s.index("</script>", a)
    Q = [q for q in json.loads(s[a:b]) if not q.get("fresh")]
    for n in (only or sets_available()):
        qs = load_set(n); check(qs); Q += qs
    s = s[:a] + json.dumps(Q, ensure_ascii=False, separators=(",", ":")) + s[b:]
    open(path, "w", encoding="utf8").write(s)
    print("bank", len(Q), "fresh sets", only or sets_available())


def strip(t):
    t = re.sub(r"</tr>", "\n", t or ""); t = re.sub(r"</t[hd]>", " | ", t)
    return re.sub(r"<[^>]+>", "", t).strip()


def blind(n):
    qs = load_set(n); rnd = random.Random(n * 97)
    lines = []
    key = {}
    for i, q in enumerate(qs, 1):
        opts = q["options"][:]; rnd.shuffle(opts)
        lines.append(f"Q{i}. {q['stem']}")
        if q["table"]: lines.append(strip(q["table"]))
        if q["stemAfter"]: lines.append(q["stemAfter"])
        for L, o in zip("ABCDE", opts):
            lines.append(f"  {L}. {o['text']}")
        key[i] = [L for L, o in zip("ABCDE", opts) if o["correct"]]
        lines.append("")
    (HERE / f"blind{n}.txt").write_text("\n".join(lines), encoding="utf8")
    (HERE / f"key{n}.json").write_text(json.dumps(key))
    print("blind paper written", len(qs))


if __name__ == "__main__":
    if sys.argv[1] == "inject": inject(sys.argv[2], [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None)
    else: blind(int(sys.argv[2]))
