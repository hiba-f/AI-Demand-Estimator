import io, datetime
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak, Spacer

S = getSampleStyleSheet()
S["BodyText"].fontSize, S["BodyText"].leading = 9.5, 13

def P(t, style="BodyText"): return Paragraph(t, S[style])
def clean(t): return escape(str(t).replace("₹", "Rs "))

def table(rows, widths):
    t = Table([[P(str(c)) for c in r] for r in rows], colWidths=widths)
    t.setStyle(TableStyle([("GRID", (0,0), (-1,-1), .5, colors.grey), ("VALIGN", (0,0), (-1,-1), "TOP"),
                           ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#e6e0f8"))]))
    return t

def build(res, detail, planner_used, name, code_url, app_url, shares):
    H = lambda t: P(t, "Heading2")
    links = " | ".join(x for x in [f"Code: {clean(code_url)}" if code_url else "", f"Live app: {clean(app_url)}" if app_url else ""] if x)
    source = ("Google Keyword Planner average monthly searches (India, English)" if planner_used
              else "Google Autocomplete rank score (India), a presence signal and not a search volume")
    s = [P("AI Question Demand Estimator", "Title"),
         P(f"{clean(name)} | {datetime.date.today():%d %B %Y}" + (f"<br/>{links}" if links else "")),
         H("1. Problem"), P("Wakefit wants to know how often people in India ask ChatGPT, Gemini and Perplexity mattress questions each month. These platforms do not publish prompt logs, so exact counts cannot be observed. This system estimates <b>relative demand</b> from public search signals, then applies a stated assumption to indicate the possible AI volume."),
         H("2. Approach"),
         P("<b>a. Keywords:</b> normalise the question (good = best, below = under, 20k = 20000), drop stop words, keep the words that carry intent."),
         P("<b>b. Related queries:</b> generate seed phrasings and expand them with Google Autocomplete for India."),
         P("<b>c. Matching:</b> a query counts for a question only if it contains all its intent words and adds only neutral words. Each query goes to one question, the most specific, so nothing is counted twice."),
         P(f"<b>d. Volume:</b> {source}. Keyword Planner close variants with identical data are counted once."),
         P("<b>e. Aggregation:</b> sum per question. Relative demand = 100 x question total / highest total."),
         P(f"<b>f. AI estimate:</b> search volume x assumed AI-to-search ratio: low {shares[0]:.1%}, base {shares[1]:.1%}, high {shares[2]:.1%}. The ratios are rough bounds taken from published ChatGPT-versus-Google comparisons (SparkToro via Search Engine Land; seoClarity; Ahrefs). They are global, ChatGPT-only figures, not measured for India or mattresses."),
         H("3. Architecture"),
         table([["Input questions", "Keyword extraction", "Related queries", "Volume lookup", "Aggregate and rank"]], [102]*5),
         Spacer(1, 4), P("Data flows left to right. New questions, for any product, go through the same steps."),
         PageBreak(),
         H("4. Implementation"), P("Python with Streamlit (web interface), pandas (processing), requests (Autocomplete) and ReportLab (this report). Questions are typed or pasted in; related queries are exported for Keyword Planner; its CSV is uploaded back; results download as CSV and PDF."),
         H("5. Results")]
    head = ["Question", "Queries", "Monthly searches" if planner_used else "Signal score", "Relative"]
    if planner_used: head.append("Est. AI asks/month: base (low-high)")
    rows = [head]
    for r in res.head(8).itertuples():
        row = [clean(r.question), r.queries, f"{r.signal:,.0f}" if planner_used else f"{r.signal:.2f}", r.relative]
        if planner_used: row.append(f"{r.ai_base:,} ({r.ai_low:,}-{r.ai_high:,})")
        rows.append(row)
    s.append(table(rows, [185, 50, 75, 50, 150] if planner_used else [285, 60, 90, 75]))
    if len(res) > 8: s.append(P("Top 8 shown; the CSV export has all questions."))
    top = res.iloc[0]
    s.append(P(f"<b>Finding:</b> \"{clean(top.question)}\" shows the strongest signal." + (" No matching data was found for some questions, which means unmeasured, not zero demand." if (res.signal == 0).any() else "")))
    col = "volume" if planner_used else "suggest_score"
    ex = [["Question", "Strongest related queries"]]
    for q in res.question.head(4):
        best = detail[detail.question == q].nlargest(3, col)["query"]
        ex.append([clean(q), clean("; ".join(best)) or "none matched"])
    s += [Spacer(1, 6), table(ex, [200, 310]),
          H("6. Limitations"), P("Search data is a proxy: people phrase AI prompts longer and more conversationally than searches. Keyword Planner may show wide ranges (their geometric midpoint is used). Rule-based matching can miss paraphrases and Hindi or regional-language queries. Autocomplete is an unofficial endpoint and does not report volume. The AI figures move directly with the assumed ratio and should not be read as measured counts."),
          H("7. Conclusion and next steps"), P("Wakefit can use the ranking to decide which questions to answer first in product pages, comparisons and buying guides. Next: add embedding-based matching, regional languages, and calibration of the AI ratio with an Indian user survey or referral traffic from AI platforms.")]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=36, bottomMargin=36).build(s)
    return buf.getvalue()
