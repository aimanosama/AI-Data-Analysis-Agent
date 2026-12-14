from typing import Any, TypedDict

import pandas as pd

from src.validation import validate_sql
from langgraph.graph import END, START, StateGraph
from src.charts import fallback_spec, validate_spec

MAX_RETRIES = 3


class AgentState(TypedDict, total=False):
    question: str
    sql: str
    safe_sql: str
    error: str
    retries: int
    status: str
    message: str
    result: Any
    chart_spec: Any
    summary: str


def build_agent(conn, schema, generate_fn, chart_fn, summarize_fn):
    def generate_node(state):
        sql = generate_fn(
            state["question"], schema,
            previous_sql=state.get("sql"), error=state.get("error"),
        )
        return {"sql": sql, "error": None}

    def check_node(state):
        sql = state["sql"]
        if sql.upper().startswith("CANNOT_ANSWER"):
            reason = sql.removeprefix("CANNOT_ANSWER:").strip().rstrip(";")
            return {"status": "refused", "message": reason}
        ok, result = validate_sql(sql)
        if not ok:
            return {"status": "rejected", "message": result}
        return {"status": "checked", "safe_sql": result}

    def execute_node(state):
        try:
            df = pd.read_sql(state["safe_sql"], conn)
            return {"status": "ok", "result": df}
        except Exception as e:
            return {"status": "failed", "error": str(e), "retries": state.get("retries", 0) + 1}

    def route_after_check(state):
        return "execute" if state["status"] == "checked" else "end"

    def route_after_execute(state):
        if state["status"] == "ok":
            return "chart"
        if state["retries"] < MAX_RETRIES:
            return "generate"
        return "end"
    
    def chart_node(state):
        df = state["result"]
        spec = fallback_spec(df)
        if spec.chart_type != "table":
            try:
                spec = validate_spec(df, chart_fn(state["question"], df))
            except Exception:
                pass
        return {"chart_spec": spec}
    
    def summarize_node(state):
        try:
            summary = summarize_fn(state["question"], state["result"])
        except Exception:
            summary = ""
        return {"summary": summary}

    graph = StateGraph(AgentState)
    graph.add_node("generate", generate_node)
    graph.add_node("check", check_node)
    graph.add_node("execute", execute_node)
    graph.add_node("chart", chart_node)
    graph.add_node("summarize", summarize_node)

    graph.add_edge(START, "generate")
    graph.add_edge("generate", "check")
    graph.add_conditional_edges("check", route_after_check, {"execute": "execute", "end": END})
    graph.add_conditional_edges("execute", route_after_execute,{"chart": "chart", "generate": "generate", "end": END})
    graph.add_edge("chart", "summarize")
    graph.add_edge("summarize", END)
    
    return graph.compile()