"""Decision-support dashboard for the course workbook and uploaded datasets."""
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from answers import answer_question
from dashboard_ui import filters, header, show_answer, show_outcomes, suggestions
from overview import show_overview
from dashboard import REQUIRED, aggregate, normalize, read_data

load_dotenv()
st.set_page_config(page_title="Matchmaking dashboard", page_icon="💍", layout="wide")

st.html(Path(__file__).with_name("dashboard.css"))
data_menu, page = header()

root = Path(__file__).resolve().parent
sample = root / "Marriage_Data.xlsx"
if not sample.is_file():
    sample = root / "matchmaking-main" / "data" / "Marriage_Data.xlsx"
with data_menu:
    st.markdown("**Data source**")
    uploaded = st.file_uploader("Upload a CSV or Excel workbook", type=["csv", "xlsx", "xls"])
    if uploaded:
        filename, content = uploaded.name, uploaded.getvalue()
        sample_data = False
    elif sample.exists():
        filename, content = sample.name, sample.read_bytes()
        sample_data = True
        st.caption("Using the sample workbook · Marriage_Data.xlsx")
    else:
        st.info("Upload a CSV or Excel file to begin.")
        st.stop()
    try:
        sheets, raw = read_data(filename, content)
        sheet = st.selectbox("Worksheet", sheets, index=sheets.index("Data") if "Data" in sheets else 0) if sheets else None
        if sheets and sheet != ("Data" if "Data" in sheets else sheets[0]):
            _, raw = read_data(filename, content, sheet)
    except ImportError:
        st.error("Excel support is unavailable. Install the packages in requirements.txt.")
        st.stop()
    except Exception as exc:
        st.error(f"Could not read this file. Check that it is a valid CSV or Excel workbook. ({type(exc).__name__})")
        st.stop()

if raw.empty or not len(raw.columns):
    st.warning("This worksheet has no data. Choose another worksheet or upload a different file.")
    st.stop()

df, invalid = normalize(raw)
missing = sorted(REQUIRED - set(df.columns))
if missing:
    st.info("The matching dashboard needs these columns: " + ", ".join(missing) + ". You can still inspect the uploaded data below.")
    a, b, c = st.columns(3)
    a.metric("Records", f"{len(raw):,}", border=True)
    b.metric("Columns", len(raw.columns), border=True)
    c.metric("Missing values", int(raw.isna().sum().sum()), border=True)
    st.subheader("Data preview")
    st.dataframe(raw.head(100), width="stretch")
    st.subheader("Data quality")
    st.dataframe(raw.isna().sum().rename("Missing values"), width="stretch")
    st.stop()

with data_menu:
    st.markdown("**Chat settings**")
    has_key = bool(os.getenv("OPENAI_API_KEY"))
    use_ai = st.toggle("AI interpretation", value=has_key, disabled=not has_key,
                       help="Send your question and aggregate tables to OpenAI. Small groups may reveal individual values.")
    if use_ai:
        st.caption("Your question and filtered summary tables will be sent to OpenAI.")
    elif not has_key:
        st.caption("Prepared answers are available. Add OPENAI_API_KEY to enable AI.")

with st.container(key="hero"):
    question, filtered = filters(df)
if filtered.empty:
    st.info("No valid records match these filters. Try a different combination.")
    st.stop()

question = question or st.session_state.pop("pending", None)
if use_ai:
    st.caption("AI interpretation is on. Questions and summary tables go to OpenAI.")

if question and question.strip():
    with st.chat_message("user"):
        st.text(question)
    with st.spinner("Analyzing the filtered data…"):
        answer = answer_question(question.strip(), filtered, use_ai, sample_data)
    if answer is None:
        st.info("I couldn't answer that with the available analyses. Try comparing success by age band, religion, dating length or income.")
    else:
        show_answer(answer, len(filtered))

if page == "Overview":
    tables = aggregate(filtered)
    show_overview(filtered, tables)
    show_outcomes(filtered, tables)
else:
    with st.container(key="agent"):
        suggestions()

st.caption("The age band includes women aged 36 or younger and men aged 39 or younger. Market balance shows the number of women minus men in this range.")
st.caption("Hover or tap the charts for group sizes. Small samples can give unstable rates. Comparisons do not establish causation.")
if sample_data:
    st.caption("Synthetic classroom data covers married couples only. Success rates here do not measure how often introductions lead to marriage.")
if invalid:
    st.warning(f"{invalid:,} rows have missing or invalid values. They appear only in the preview.")


with st.expander("Data preview and quality"):
    st.dataframe(raw.head(100), width="stretch")
    st.caption(f"Showing up to 100 of {len(raw):,} uploaded rows.")
    st.dataframe(raw.isna().sum().rename("Missing values"), width="stretch")
