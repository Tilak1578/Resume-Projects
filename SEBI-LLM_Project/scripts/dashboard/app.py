import streamlit as st
import requests

API_URL = "http://localhost:8000"

st.set_page_config(page_title="SEBI MF Intelligence Copilot", page_icon="📘")
st.title("SEBI Mutual Fund Regulatory Intelligence Copilot")

with st.sidebar:
    st.header("Filters")
    only_current = st.checkbox("Only show current (non-superseded) sources in the inspector", value=False)
    st.caption("Note: this only filters what's *displayed* — it doesn't change what the model actually used to answer.")

question = st.text_input("Ask a question about SEBI mutual fund regulations:")

if st.button("Ask") and question:
    with st.spinner("Searching regulations..."):
        try:
            response = requests.post(f"{API_URL}/ask", json={"question": question}, timeout=60)
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.ConnectionError:
            st.error("Can't reach the backend. Is the FastAPI server running (uvicorn)?")
            data = None
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 422:
                st.error("Please ask a more complete question (at least 3 characters).")
            else:
                st.error(f"Backend returned an error: {e.response.status_code}")
            data = None
        except Exception as e:
            st.error(f"Something went wrong: {e}")
            data = None
    if data:
        if data["status"] == "abstained":
            st.warning(f"**Could not find a confident answer.**\n\n{data['answer']}")
            st.caption(f"Reason: {data['reason']}")
        elif data["status"] == "error":
            st.error(data["answer"])
        else:
            sources = data["sources"]
            has_historical = any(s["status"] != "current" for s in sources)
            avg_score = sum(s["rerank_score"] for s in sources) / len(sources) if sources else 0

            if has_historical:
                st.info("**Moderate confidence** — this answer relies partly on historical/superseded documents.")
            elif avg_score >= 3:
                st.success("**High confidence** — based on well-matched, current regulatory text.")
            else:
                st.info("**Moderate confidence** — based on current documents with a weaker topical match.")

            st.write(data["answer"])

            display_sources = [s for s in sources if s["status"] == "current"] if only_current else sources
            with st.expander(f"View {len(display_sources)} source passage(s)"):
                if not display_sources:
                    st.caption("No sources match the current filter.")
                for s in display_sources:
                    badge = "🟢 current" if s["status"] == "current" else "🟡 historical"
                    st.markdown(f"**[{s['source_id']}]** {badge} · rerank score: {s['rerank_score']:.2f}")
                    st.caption(s["citation"])
                    st.divider()