"""Ahrefs ranges: '>100' is min 101 with no max; '<100' is 0 to 99. Bounds are summed, never guessed."""
import io
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak
from engine import keywords
from report import clean

def read(data):
    df = pd.read_csv(io.BytesIO(data), encoding="utf-8-sig")
    df["keyword"] = df["keyword"].str.strip().str.lower()
    return df.drop_duplicates(["question", "keyword"])

def summarize(questions, df):
    rows = []
    for q in questions:
        g = df[df.question.map(lambda x: set(keywords(x)) == set(keywords(q)))]
        low = int(g.volume_min.sum())
        high = None if g.empty or g.volume_max.isna().any() else int(g.volume_max.sum())
        rows.append({"question": q, "keywords": len(g), "low": low, "high": high})
    top = max((r["low"] for r in rows), default=0)
    for r in rows:
        if not r["keywords"]: r["demand"], r["index"] = "Not measured", None
        else:
            r["demand"] = f"at least {r['low']:,}" if r["high"] is None else f"{r['low']:,} to {r['high']:,}"
            r["index"] = round(100 * r["low"] / top) if top else 0
    return sorted(rows, key=lambda r: (r["keywords"] > 0, r["low"]), reverse=True)

def build(rows, name="Hiba", code_url="", app_url="", shares=(.005, .075, .18)):
    S = getSampleStyleSheet()
    S["BodyText"].fontSize, S["BodyText"].leading = 10, 14
    P = lambda t, s="BodyText": Paragraph(t, S[s])
    H = lambda t: P(t, "Heading2")
    def T(data, widths):
        t = Table([[P(str(c)) for c in r] for r in data], colWidths=widths)
        t.setStyle(TableStyle([("GRID", (0,0), (-1,-1), .5, colors.grey), ("VALIGN", (0,0), (-1,-1), "TOP"),
                               ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#e6e0f8"))]))
        return t
    links = " | ".join(f"{k}: {clean(v)}" for k, v in (("Code", code_url), ("App", app_url)) if v)
    table = [["Question", "Keywords", "Monthly searches", "Lower-bound index", f"AI asks at {shares[1]:.1%}"]]
    for r in rows:
        ok = r["keywords"] > 0
        table.append([clean(r["question"]), r["keywords"], r["demand"], r["index"] if ok else "-",
                      f"about {r['low'] * shares[1]:,.0f} or more ({r['low'] * shares[0]:,.0f} to {r['low'] * shares[2]:,.0f} on the floor)" if ok else "-"])
    got = [r for r in rows if r["keywords"]]
    missing = len(rows) - len(got)
    finding = "No keyword data has been supplied."
    if got:
        a = got[0]
        finding = f"\"{clean(a['question'])}\" has the highest demonstrated floor ({a['low']:,} searches a month)."
        if any(r["high"] is None for r in got[1:]):
            finding += " Other questions have open-ended ranges, so this order is indicative and not proven."
    if missing: finding += f" {missing} question(s) have no keyword data yet; this does not mean zero demand."
    s = [P("Estimating Demand for Mattress Questions on AI Platforms", "Title"),
         P(f"Approach and results | {clean(name)}" + (f"<br/>{links}" if links else "")),
         H("1. Problem"), P("Wakefit wants to know how often people in India ask ChatGPT, Gemini and Perplexity certain mattress questions each month. These platforms do not publish prompt logs, so the count cannot be observed. I estimate <b>relative demand</b> from public search data and treat AI figures as assumption-based."),
         H("2. Key idea"), P("The same need is worded in many ways. Each question is treated as an <b>intent</b>, represented by a group of related search keywords."),
         H("3. Method"),
         T([["Step", "What happens"],
            ["1. Input", "Accept any list of questions."],
            ["2. Keywords", "Unify synonyms (good = best, below = under, 20k = 20000) and remove filler words."],
            ["3. Related queries", "Generate phrasings and expand them with Google Autocomplete (India)."],
            ["4. Volume", "Collect India keyword volumes from Ahrefs and record each keyword against its question in a CSV."],
            ["5. Ranges", "Ahrefs '&gt;100' is stored as minimum 101, maximum unknown. '&lt;100' is stored as 0 to 99. No exact figure is invented."],
            ["6. Aggregate", "Add lower bounds and upper bounds separately. If any keyword has no maximum, the question total has none."],
            ["7. Rank", "Order by lower bound. Index = 100 x lower bound / highest lower bound."]], [105, 410]),
         H("4. Architecture"), T([["Questions", "Keywords", "Related queries", "Ahrefs CSV", "Bounds and ranking"]], [103]*5),
         PageBreak(),
         H("5. Implementation"), P("Python with Streamlit, pandas, requests and ReportLab. The app accepts new questions; their Ahrefs rows are added to the CSV and processed the same way. A Google Keyword Planner CSV is also supported."),
         H("6. Results"), T(table, [175, 55, 95, 65, 125]),
         P(f"<b>Finding:</b> {finding}"),
         H("7. AI estimate"), P(f"AI asks = search floor x assumed AI-to-search ratio: {shares[0]:.1%} (low), {shares[1]:.1%} (base), {shares[2]:.1%} (high). These are rough bounds from published ChatGPT-versus-Google comparisons (SparkToro via Search Engine Land; seoClarity; Ahrefs). They are global, ChatGPT-only figures, not measured for India, mattresses, Gemini or Perplexity. The figures are illustrative."),
         H("8. Limitations"), P("Ahrefs reports coarse ranges here, so totals are bounds and differences between questions may not be meaningful. Similar keywords may overlap or be grouped by the tool, so sums can overstate demand. Keyword coverage differs between questions and affects the ranking. Search behaviour is only a proxy for AI prompting, which is longer and more conversational. Nothing here is a verified count of AI prompts."),
         H("9. Use for Wakefit and next steps"), P("Use the results to choose which questions to cover in product pages and buying guides. Next: obtain exact volumes from a paid keyword tool, compare the same number of keywords per question, add regional languages and calibrate the AI ratio with a user survey.")]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=36, bottomMargin=36).build(s)
    return buf.getvalue()
