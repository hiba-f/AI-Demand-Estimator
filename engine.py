"""Demand estimation: keywords -> related queries -> volume -> aggregate."""
import io, re, time, requests
import pandas as pd

STOP = set("a an the is are am i me my we you should can which what who how do does to for of on in at than and or with it be there india".split())
SYN = {"good":"best","top":"best","better":"vs","versus":"vs","or":"vs","below":"under","within":"under",
       "mattresses":"mattress","pillows":"pillow","backache":"back pain","purchase":"buy"}
WEAK = {"best","buy","vs"}   # ignored when the question has 2+ specific words
# extra words a related query may add without changing its intent
FILLER = set("best buy vs online brand brands company review reviews reddit quora price india indian which in for 2025 2026 2027 rs inr rupees lower upper relief orthopedic mattress".split())

def tokens(text):
    t = text.lower().replace("₹", " ")
    t = re.sub(r"(\d),(?=\d)", r"\1", t)
    t = re.sub(r"\b(\d+)\s*k\b", lambda m: str(int(m[1]) * 1000), t)
    out = []
    for w in re.findall(r"[a-z0-9]+", t):
        out += SYN.get(w, w).split()
    return [w for w in out if w not in STOP]

def keywords(question):
    tk = list(dict.fromkeys(tokens(question)))
    specific = [w for w in tk if w not in WEAK]
    return specific if len(specific) >= 2 else tk

def seeds(question):
    core = keywords(question)
    phrase = " ".join(tokens(question))
    s = [phrase, phrase + " india", " ".join(core)]
    if "vs" in tokens(question):
        names = [w for w in core if w not in ("mattress", "vs")]
        if len(names) >= 2:
            a, b = names[:2]
            s += [f"{a} vs {b}", f"{b} vs {a}", f"{a} vs {b} mattress"]
    if "back" in core:
        s += ["best mattress for back pain", "mattress for back pain", "orthopedic mattress for back pain"]
    if "under" in core:
        s += ["best " + " ".join(core), " ".join(core).replace("under", "below")]
    if "best" in core:
        s += ["best " + " ".join(w for w in core if w != "best") + " brand in india"]
    return list(dict.fromkeys(x.strip() for x in s if x.strip()))

def autocomplete(q):
    r = requests.get("https://suggestqueries.google.com/complete/search",
                     params={"client": "firefox", "hl": "en", "gl": "in", "q": q},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
    r.raise_for_status()
    return r.json()[1]

def assign(query, questions):
    """Give a query to at most ONE question (the most specific match): no double counting."""
    q = set(tokens(query))
    best, size = None, 0
    for question in questions:
        core = set(keywords(question))
        if core <= q and not (q - core - FILLER) and len(core) > size:
            best, size = question, len(core)
    return best

def related_queries(questions, fetch=autocomplete, pause=0.2):
    found, errors = {}, 0
    for question in questions:
        for seed in seeds(question):
            found.setdefault(seed, 0.0)
            try:
                for rank, s in enumerate(fetch(seed), 1):
                    found[s.lower()] = max(found.get(s.lower(), 0.0), 1 / rank)
                time.sleep(pause)
            except Exception:
                errors += 1
    rows = [(assign(k, questions), k, round(v, 3)) for k, v in found.items()]
    df = pd.DataFrame([r for r in rows if r[0]], columns=["question", "query", "suggest_score"])
    return df.sort_values(["question", "suggest_score"], ascending=[True, False]), errors

def to_number(x):
    """Handles 1900, '1,900', '1K - 10K' (geometric midpoint of the range)."""
    parts = re.findall(r"([\d.]+)\s*([KkMm]?)", str(x).replace(",", ""))
    nums = [float(n) * {"k": 1e3, "m": 1e6, "": 1}[u.lower()] for n, u in parts]
    if not nums: return 0.0
    return (nums[0] * nums[1]) ** 0.5 if len(nums) > 1 else nums[0]

def read_planner(data: bytes):
    """Read a Keyword Planner CSV export (UTF-16 tab) or any CSV with keyword + volume."""
    enc = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    lines = data.decode(enc).splitlines()
    start = next(i for i, l in enumerate(lines) if l.lower().lstrip('"').startswith("keyword") and ("searches" in l.lower() or "volume" in l.lower()))
    sep = "\t" if "\t" in lines[start] else ","
    df = pd.read_csv(io.StringIO("\n".join(lines[start:])), sep=sep)
    cols = {c.lower().strip(): c for c in df.columns}
    vol = next(c for k, c in cols.items() if "avg. monthly" in k or "volume" in k)
    out = pd.DataFrame({"query": df[cols["keyword"]].astype(str).str.lower(),
                        "volume": df[vol].map(to_number)})
    monthly = [c for c in df.columns if c.lower().startswith("searches:")]
    out["series"] = df[monthly].fillna(0).astype(str).agg("|".join, axis=1) if monthly else ""
    return out

def estimate(questions, related, planner=None, shares=(0.005, 0.075, 0.18)):
    if planner is not None:
        p = planner.copy()
        p["question"] = p["query"].map(lambda k: assign(k, questions))
        p = p.dropna(subset=["question"])
        # Planner reports the same numbers for close variants: count them once
        p["key"] = p.apply(lambda r: r["series"] if r["series"] else " ".join(sorted(tokens(r["query"]))), axis=1)
        p = p.drop_duplicates(["question", "key"])
        value, detail = p.groupby("question")["volume"].sum(), p[["question", "query", "volume"]]
    else:
        value, detail = related.groupby("question")["suggest_score"].sum(), related
    res = pd.DataFrame({"question": questions})
    res["signal"] = res["question"].map(value).fillna(0)
    res["queries"] = res["question"].map(detail.groupby("question").size()).fillna(0).astype(int)
    top = res["signal"].max()
    res["relative"] = (100 * res["signal"] / top).round().astype(int) if top else 0
    if planner is not None:
        for name, s in zip(("ai_low", "ai_base", "ai_high"), shares):
            res[name] = (res["signal"] * s).round().astype(int)
    return res.sort_values("signal", ascending=False).reset_index(drop=True), detail
