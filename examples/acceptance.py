"""Independent acceptance checks for the example briefs, written before any line ran on them and never shown to a
contract author: each compares a generated module with a reference over thousands of inputs.

    uv run python examples/acceptance.py NAME RUN/round_NN      # NAME: money, bands, slug, duration, isbn, ranges

Prints {name, cases, failures, examples}. A fresh-session trial keeps its own acceptance cases outside the contract
until after the run (docs/CODING.md); these belong to the briefs the examples were authored from, so use new briefs
and new checks to test a fresh author."""
import importlib.util, json, random, re, string, sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

def load(dirpath, stem):
    spec = importlib.util.spec_from_file_location(stem, Path(dirpath) / f"{stem}.py")
    mod = importlib.util.module_from_spec(spec); sys.modules[stem] = mod; spec.loader.exec_module(mod); return mod

def outcome(fn, *a):
    try:
        return ("ok", fn(*a))
    except ValueError:
        return ("ValueError", None)
    except Exception as e:  # any other exception is its own outcome
        return (type(e).__name__, None)

def check(name, cases, actual, expected):
    fails, ex = 0, []
    for c in cases:
        a, e = actual(*c), expected(*c)
        if a != e or (a[0] == "ok" and type(a[1]) is not type(e[1])):
            fails += 1
            if len(ex) < 6: ex.append({"input": repr(c), "got": repr(a), "want": repr(e)})
    return {"name": name, "cases": len(cases), "failures": fails, "examples": ex}

R = random.Random(20261112)

# ── B1 money.percent_of ──
def ref_percent(amount, bp):
    q = (Decimal(amount) * Decimal(bp) / Decimal(10000)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return ("ok", int(q))
def o_money(d):
    m = load(d, "money")
    cases = [(a, b) for a in range(-300, 301) for b in (0, 1, 50, 99, 100, 101, 150, 250, 333, 5000, 9999, 10000, 12345, 20000)]
    cases += [(R.randrange(-10**6, 10**6), R.randrange(0, 30000)) for _ in range(3000)]
    cases += [(10**20 + 1, 5000), (-(10**20) - 1, 5000), (2**63 + 7, 3), (-(2**63) - 7, 3), (10**30 + 5, 1)]
    return check("money.percent_of", cases, lambda *c: outcome(m.percent_of, *c), ref_percent)

# ── B2 bands.age_band ──
def ref_band(age):
    if age < 0: return ("ValueError", None)
    return ("ok", "child" if age <= 12 else "teen" if age <= 19 else "adult" if age <= 64 else "senior")
def o_bands(d):
    m = load(d, "bands")
    cases = [(a,) for a in range(-50, 300)] + [(10**18,), (-(10**18),)]
    return check("bands.age_band", cases, lambda *c: outcome(m.age_band, *c), ref_band)

# ── B3 slug.slugify ──
def ref_slug(title):
    low = "".join(ch.lower() if ch in string.ascii_letters else ch for ch in title)
    s = re.sub(r"[^a-z0-9]+", "-", low).strip("-")
    return ("ok", s) if s else ("ValueError", None)
def o_slug(d):
    m = load(d, "slug")
    alphabet = string.ascii_letters + string.digits + " -_.,!?'\"/\t\n" + "éÉüßçİK" + "ΣσЖж中文" + "①²٣"
    fixed = ["Hello, World!", "  leading", "trailing  ", "a--b", "---", "", "Ünïcödé", "İstanbul", "Kelvin K sign", "x²", "٣ arabic three",
             "ALLCAPS", "MiXeD 123", "a", "-a-", "émile zola", "ﬁle", "Straße"]
    cases = [(t,) for t in fixed] + [("".join(R.choice(alphabet) for _ in range(R.randrange(0, 14))),) for _ in range(4000)]
    return check("slug.slugify", cases, lambda *c: outcome(m.slugify, *c), ref_slug)

# ── B4 duration.parse_duration ──
DUR = re.compile(r"(?:([0-9]+)h)?(?:([0-9]+)m)?(?:([0-9]+)s)?")
def ref_dur(text):
    mt = DUR.fullmatch(text)
    if not text or mt is None: return ("ValueError", None)
    h, mi, s = (int(g) if g is not None else 0 for g in mt.groups())
    return ("ok", h * 3600 + mi * 60 + s)
def o_duration(d):
    m = load(d, "duration")
    fixed = ["1h30m", "45s", "2h", "1h5s", "10m0s", "0s", "00h", "", "h", "1", "1m1h", "1h1h", "1H", " 1h", "1h ", "+1h", "-1h", "1.5h",
             "1h30", "30m1", "²h", "٣m", "1hm", "1d", "1h30m45s", "0h0m0s", "007s", "1h2m3s4s", "hms", "1s1m"]
    pieces = ["1", "0", "12", "007", "h", "m", "s", "H", "x", " ", "-", "٣", ""]
    cases = [(t,) for t in fixed] + [("".join(R.choice(pieces) for _ in range(R.randrange(0, 6))),) for _ in range(5000)]
    return check("duration.parse_duration", cases, lambda *c: outcome(m.parse_duration, *c), ref_dur)

# ── B5 isbn chain ──
def ref_digit(ch, last):
    if isinstance(ch, str) and len(ch) == 1 and ch in "0123456789": return ("ok", int(ch))
    if ch == "X" and last is True: return ("ok", 10)
    return ("ValueError", None)
def ref_checksum(digits):
    if len(digits) != 10: return ("ValueError", None)
    total = 0
    for i, ch in enumerate(digits):
        v = ref_digit(ch, i == 9)
        if v[0] != "ok": return v
        total += (10 - i) * v[1]
    return ("ok", total)
def ref_valid(text):
    c = ref_checksum(text.replace("-", ""))
    return ("ok", c[0] == "ok" and c[1] % 11 == 0)
def gen_isbn():
    body = [R.randrange(10) for _ in range(9)]
    chk = (11 - sum((10 - i) * v for i, v in enumerate(body)) % 11) % 11
    return "".join(map(str, body)) + ("X" if chk == 10 else str(chk))
def o_isbn(d):
    m = load(d, "isbn")
    res = []
    dcases = [(c, l) for c in list("0123456789Xx -a²٣") + ["", "10", "X0"] for l in (True, False)]
    res.append(check("isbn.isbn_digit", dcases, lambda *c: outcome(m.isbn_digit, *c), ref_digit))
    good = [gen_isbn() for _ in range(1500)]
    mangled = []
    for g in good[:1500]:
        i = R.randrange(10)
        mangled.append(g[:i] + R.choice("0123456789X") + g[i + 1:])
    ccases = [(g,) for g in good + mangled] + [(s,) for s in ["", "123456789", "12345678901", "X123456789", "123456789x", "12345 6789"]]
    res.append(check("isbn.isbn_checksum", ccases, lambda *c: outcome(m.isbn_checksum, *c), ref_checksum))
    vtexts = good + mangled + [g[:3] + "-" + g[3:6] + "-" + g[6:] for g in good[:300]] + ["", "-", "0-306-40615-2", "0306406152", "0306406153",
             "X306406152", "030640615X", "03064061 52", "0-306-40615-2-", "--0306406152", "0306406152 ", "080442957X", "080442957x"]
    res.append(check("isbn.is_valid_isbn10", [(t,) for t in vtexts], lambda *c: outcome(m.is_valid_isbn10, *c), ref_valid))
    return {"name": "isbn", "parts": res, "cases": sum(r["cases"] for r in res), "failures": sum(r["failures"] for r in res)}

# ── B6 ranges.merge_ranges ──
def ref_merge(ranges):
    for s, e in ranges:
        if s > e: return ("ValueError", None)
    cover = set()
    for s, e in ranges: cover.update(range(s, e))
    out, pts = [], sorted(cover)
    for p in pts:
        if out and out[-1][1] == p: out[-1][1] = p + 1
        else: out.append([p, p + 1])
    return ("ok", [tuple(x) for x in out])
def o_ranges(d):
    m = load(d, "ranges")
    def run(rs):
        before = [tuple(x) for x in rs]
        got = outcome(m.merge_ranges, rs)
        if [tuple(x) for x in rs] != before: return ("MUTATED_INPUT", None)
        if got[0] == "ok" and isinstance(got[1], list): got = ("ok", [tuple(x) if isinstance(x, (list, tuple)) else x for x in got[1]]) if all(isinstance(x, tuple) for x in got[1]) else ("NOT_TUPLES", got[1])
        return got
    fixed = [[], [(1, 3), (3, 5)], [(1, 3), (4, 5)], [(5, 5)], [(3, 1)], [(1, 10), (2, 3)], [(4, 6), (1, 2)], [(0, 0), (0, 1)], [(-5, -1), (-1, 2)], [(1, 2), (2, 2), (2, 3)]]
    rand = []
    for _ in range(3000):
        rs = []
        for _ in range(R.randrange(0, 6)):
            s = R.randrange(-6, 8); e = s + R.randrange(-1, 5) if R.random() < 0.08 else s + R.randrange(0, 5)
            rs.append((s, e))
        rand.append(rs)
    cases = [(list(rs),) for rs in fixed + rand]
    return check("ranges.merge_ranges", cases, lambda rs: run(list(rs)), lambda rs: ref_merge(rs))

ORACLES = {"money": o_money, "bands": o_bands, "slug": o_slug, "duration": o_duration, "isbn": o_isbn, "ranges": o_ranges}
if __name__ == "__main__":
    print(json.dumps(ORACLES[sys.argv[1]](sys.argv[2]), indent=1))
