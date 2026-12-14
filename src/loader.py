import re
import sqlite3
from pathlib import Path

import pandas as pd

def clean_name(name, fallback="col"):
    name = str(name).replace("%", "pct")
    # \w preserves Unicode letters and digits, including Arabic characters.
    name = re.sub(r"[^\w]+", "_", name).strip("_").lower()
    match = re.match(r"^(\d+)_(.+)$", name)
    if match:
        name = f"{match.group(2)}_{match.group(1)}"
    if not name:
        return fallback
    if name[0].isdigit():
        name = f"_{name}"
    return name

def read_data(file_name):
    path = Path("data") / file_name
    if path.suffix == ".csv":
        return {path.stem: pd.read_csv(path)}
    return pd.read_excel(path, sheet_name=None)

def clean_data(data):
    cleaned = {}
    for sheet_name, df in data.items():
        df = df.rename(columns=clean_name)
        cleaned[clean_name(sheet_name)] = df
    return cleaned


def load_file_to_sqlite(path, db_path=":memory:"):
    conn = sqlite3.connect(db_path,check_same_thread=False)
    for name, df in clean_data(read_data(path)).items():
        df.to_sql(name, conn, if_exists="replace", index=False)
    return conn
