# AI Data Analysis Agent

An AI agent that answers questions about your data. Upload an Excel or CSV file, ask in Arabic or English, and get a short answer, a table, a chart, and the SQL query behind it.

## How it works

![graph](graph.png)

1. **generate**: Gemini writes an SQL query from the question and the database schema.
2. **check**: `validate_sql` accepts SELECT/WITH only, one statement, and wraps it in `LIMIT 1000`. Questions the data cannot answer and requests to change the data stop here.
3. **execute**: runs the query on SQLite. If it fails, the error goes back to Gemini to fix (max 3 retries).
4. **chart**: picks bar, line, pie or table. Gemini suggests, Python validates with a fallback.
5. **summarize**: a 1-2 sentence answer in the user's language, using only numbers from the result.

## Tech stack

LangGraph, Gemini (via `langchain-google-genai`), SQLite, pandas, Streamlit, Plotly, LangSmith.

## Run it

Requires Python 3.10 or newer.

**1. Create and activate a virtual environment**

Windows:

    python -m venv .venv
    .venv\Scripts\activate

macOS / Linux:

    python3 -m venv .venv
    source .venv/bin/activate

**2. Install the requirements**

    pip install -r requirements.txt

**3. Add your keys**

Copy `.env.example` to `.env`:

    copy .env.example .env      (Windows)
    cp .env.example .env        (macOS / Linux)

Then open `.env` and fill in your Gemini API key and model name. LangSmith keys are optional, for tracing.

**4. Start the app**

    streamlit run app.py

Upload an Excel file (each sheet becomes a table) or a CSV file from the sidebar, then ask a question.

## Design decisions

- **Schema in the prompt:** CREATE TABLE statements, sample rows, distinct values of low-cardinality columns, date ranges, and detected relationships (PK/FK by uniqueness, name match and 95% value containment).
- **Safety:** SELECT only, forbidden keywords blocked, `CANNOT_ANSWER` for questions the data can't answer. Rejections never retry; only execution errors retry.
- **Read-only copy:** the uploaded file is loaded into an in-memory SQLite database, so the original file is never modified.
- **Observability:** LangSmith traces every node with token counts per request.