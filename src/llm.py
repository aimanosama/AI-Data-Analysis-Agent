import os
import re

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from src.charts import ChartSpec
from src.prompts import SQL_SYSTEM_PROMPT, CHART_SYSTEM_PROMPT, SUMMARY_SYSTEM_PROMPT

load_dotenv()


def get_llm():
    return ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL"))


def to_text(content):
    if isinstance(content, list):
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
    return content


def clean_sql(text):
    text = to_text(text).strip()
    match = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    return (match.group(1) if match else text).strip().rstrip(";") + ";"


def generate_sql(question, schema, previous_sql=None, error=None, llm=None):
    llm = llm or get_llm()
    messages = [
        ("system", SQL_SYSTEM_PROMPT.format(schema=schema)),
        ("human", question),
    ]
    if error:
        messages.append(("ai", previous_sql))
        messages.append(("human", f"That query failed with this error: {error}\nFix it and output only the corrected SQL. Keep following all the rules from the system prompt."))
    return clean_sql(llm.invoke(messages).content)

def suggest_chart(question, df, llm=None):
    llm = llm or get_llm()
    chart_llm = llm.with_structured_output(ChartSpec)
    messages = [
        ("system", CHART_SYSTEM_PROMPT),
        ("human", f"Question: {question}\n\nColumns and types:\n{df.dtypes.to_string()}\n\nFirst rows:\n{df.head(5).to_string()}"),
    ]
    return chart_llm.invoke(messages)

def summarize_result(question, df, llm=None, max_rows=20):
    llm = llm or get_llm()
    messages = [
        ("system", SUMMARY_SYSTEM_PROMPT),
        ("human", f"Question: {question}\n\nData ({len(df)} rows, showing up to {max_rows}):\n{df.head(max_rows).to_string(index=False)}"),
    ]
    return to_text(llm.invoke(messages).content).strip()