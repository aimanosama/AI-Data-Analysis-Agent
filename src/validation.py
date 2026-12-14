import re

FORBIDDEN = ("INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "REPLACE",
             "ATTACH", "DETACH", "PRAGMA", "VACUUM", "TRUNCATE")


def validate_sql(sql, max_rows=1000):
    sql = re.sub(r"--[^\n]*", "", sql)
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL).strip().rstrip(";").strip()

    if not sql:
        return False, "Empty query."
    if ";" in sql:
        return False, "Only one statement is allowed."
    if not re.match(r"(?is)^(select|with)\b", sql):
        return False, "Only SELECT queries are allowed."

    no_text = re.sub(r"'[^']*'|\"[^\"]*\"", "", sql)
    for word in FORBIDDEN:
        if re.search(rf"(?i)\b{word}\b", no_text):
            return False, f"Forbidden keyword: {word}."

    return True, f"SELECT * FROM ({sql}) LIMIT {max_rows};"