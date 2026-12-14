from pathlib import Path

import streamlit as st

from src.agent import build_agent
from src.charts import build_figure
from src.llm import generate_sql, suggest_chart, summarize_result
from src.loader import load_file_to_sqlite
from src.schema import build_schema

st.set_page_config(page_title="AI Data Analysis Agent", layout="wide")
st.markdown(
    """
    <style>
    [data-testid="stChatMessageContent"] p,
    [data-testid="stChatMessageContent"] li,
    [data-testid="stMarkdownContainer"] p {
        unicode-bidi: plaintext;
        text-align: start;
    }
    [data-testid="stChatInput"] textarea {
        unicode-bidi: plaintext;
        text-align: start;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.title("AI Data Analysis Agent")


def render_answer(out):
    status = out["status"]
    if status == "ok":
        if out.get("summary"):
            st.write(out["summary"])
        with st.expander("SQL"):
            st.code(out["safe_sql"], language="sql")

        df = out["result"]
        num_cols = df.select_dtypes("number").columns
        styled = df.style.format("{:,.2f}", subset=num_cols)

        fig = build_figure(df, out["chart_spec"])
        if fig:
            table_col, chart_col = st.columns(2)
            table_h = min(350, 35 * (len(df) + 1) + 3)
            with table_col:
                st.dataframe(
                    styled, height=table_h, hide_index=True, use_container_width=True
                )
            with chart_col:
                title = out["chart_spec"].title
                if title:
                    st.markdown(f"**{title}**")
                fig.update_layout(
                    title=dict(text=""),
                    height=350,
                    margin=dict(t=10, b=40, l=10, r=10),
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.dataframe(styled, hide_index=True, use_container_width=True)
    elif status == "failed":
        st.error(f"Could not run the query after {out['retries']} tries.")
        st.caption(out.get("error", ""))
    else:
        st.warning(out.get("message", "This question cannot be answered."))


uploaded = st.sidebar.file_uploader("Upload an Excel or CSV file", type=["xlsx", "xls", "csv"])

if uploaded and st.session_state.get("file_name") != uploaded.name:
    Path("data").mkdir(exist_ok=True)
    (Path("data") / uploaded.name).write_bytes(uploaded.getbuffer())
    with st.spinner("Reading the file..."):
        conn = load_file_to_sqlite(uploaded.name)
        schema = build_schema(conn)
    st.session_state.update(
        file_name=uploaded.name,
        schema=schema,
        agent=build_agent(conn, schema, generate_sql, suggest_chart, summarize_result),
        history=[],
    )

if "agent" not in st.session_state:
    st.info("Upload a file from the sidebar to start.")
    st.stop()

with st.sidebar.expander("Schema sent to the model"):
    st.code(st.session_state.schema, language="sql")

for question, out in st.session_state.history:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        render_answer(out)

question = st.chat_input("Ask a question about your data")
if question:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            out = st.session_state.agent.invoke({"question": question, "retries": 0})
        render_answer(out)
    st.session_state.history.append((question, out))