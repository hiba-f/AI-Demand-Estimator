import streamlit as st
from engine import related_queries, read_planner, estimate, seeds
from report import build
import ahrefs

st.set_page_config(page_title="AI Demand Estimator", layout="wide")
st.title("AI Question Demand Estimator")
DEFAULT = """Which is the best mattress in India?
Which mattress is good for back pain?
Is Wakefit better than Sleepwell?
Which mattress should I buy under ₹20,000?"""
text = st.text_area("1. Questions (one per line)", DEFAULT, height=130)
questions = list(dict.fromkeys(q.strip() for q in text.splitlines() if q.strip()))

ah = st.file_uploader("Upload Ahrefs CSV (ranges)", type="csv", key="ahrefs")
if ah:
    try:
        rows = ahrefs.summarize(questions, ahrefs.read(ah.getvalue()))
    except Exception as e:
        st.error(f"Could not read that CSV: {e!r}"); st.stop()
    st.caption("Ranges, not exact volumes. Order uses lower bounds and is indicative.")
    st.dataframe(rows, width="stretch")
    st.download_button("Download two-page PDF", ahrefs.build(rows, st.text_input("Your name", "Hiba"), st.text_input("GitHub link"), st.text_input("Live app link")), "Wakefit_approach_results.pdf", "application/pdf")
    st.stop()

if st.button("2. Find related queries", type="primary") and questions:
    with st.spinner("Collecting queries..."):
        st.session_state.rel, err = related_queries(questions)
        st.session_state.qs = questions
    if err: st.warning(f"{err} autocomplete requests failed. Check your internet connection and retry.")

if st.session_state.get("qs") != questions:
    st.stop()
rel = st.session_state.rel
st.dataframe(rel, width="stretch")
terms = list(dict.fromkeys([s for q in questions for s in seeds(q)] + list(rel["query"])))
st.download_button("Download keywords for Keyword Planner", "\n".join(terms), "keywords.txt")

up = st.file_uploader("3. Upload Keyword Planner CSV (optional, gives real volumes)", type="csv")
st.caption("AI-to-search ratio assumptions (%)")
c = st.columns(3)
shares = tuple(c[i].number_input(n, 0.0, 100.0, v) / 100 for i, (n, v) in enumerate([("Low", 0.5), ("Base", 7.5), ("High", 18.0)]))
planner = None
if up:
    try: planner = read_planner(up.getvalue())
    except Exception as e:
        st.error(f"Could not read that CSV: {e!r}"); st.stop()
res, detail = estimate(questions, rel, planner, shares)
if res.signal.sum() == 0:
    st.error("No data matched these questions, so there is nothing to rank."); st.stop()

st.subheader("4. Results" + ("" if up else " (autocomplete proxy, not search volume)"))
st.dataframe(res, width="stretch")
st.bar_chart(res.set_index("question")["relative"], horizontal=True)
st.download_button("Download results CSV", res.to_csv(index=False).encode("utf-8-sig"), "results.csv")

