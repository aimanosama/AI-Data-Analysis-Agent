from src.agent import build_agent
from src.llm import generate_sql, suggest_chart, summarize_result

agent = build_agent(None, "", generate_sql, suggest_chart, summarize_result)
png = agent.get_graph().draw_mermaid_png()

with open("graph.png", "wb") as f:
    f.write(png)