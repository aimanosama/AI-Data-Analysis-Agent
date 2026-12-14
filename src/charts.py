from typing import Literal, Optional

import pandas as pd
from pydantic import BaseModel


class ChartSpec(BaseModel):
    chart_type: Literal["bar", "line", "pie", "table"]
    x: Optional[str] = None
    y: Optional[str] = None
    title: str = ""


def numeric_columns(df):
    return [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]


def fallback_spec(df, title=""):
    nums = numeric_columns(df)
    others = [c for c in df.columns if c not in nums]
    if len(df) < 2 or not nums or not others:
        return ChartSpec(chart_type="table", title=title)
    return ChartSpec(chart_type="bar", x=others[0], y=nums[0], title=title)


def validate_spec(df, spec):
    if spec.chart_type == "table":
        return spec
    if spec.x not in df.columns or spec.y not in df.columns:
        return fallback_spec(df, spec.title)
    if not pd.api.types.is_numeric_dtype(df[spec.y]) or len(df) < 2:
        return fallback_spec(df, spec.title)
    return spec


def build_figure(df, spec):
    import plotly.express as px

    if spec.chart_type == "bar":
        return px.bar(df, x=spec.x, y=spec.y, title=spec.title)
    if spec.chart_type == "line":
        return px.line(df, x=spec.x, y=spec.y, title=spec.title, markers=True)
    if spec.chart_type == "pie":
        return px.pie(df, names=spec.x, values=spec.y, title=spec.title)
    return None