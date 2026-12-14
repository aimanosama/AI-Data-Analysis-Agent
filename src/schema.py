def get_table_names(conn):
    query = """
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
    """
    return [row[0] for row in conn.execute(query).fetchall()]

def get_table_columns(conn, table_name):
    rows = conn.execute(f'PRAGMA table_info("{table_name}")').fetchall()
    return [(row[1], row[2]) for row in rows]

def get_tables_info(conn):
    return {table: get_table_columns(conn, table) for table in get_table_names(conn)}

def describe_column(conn, table_name, col_name, col_type, max_distinct):
    DATE_TYPES = ("TIMESTAMP", "DATE", "DATETIME")
    if col_type == "TEXT":
        n = conn.execute(f'SELECT COUNT(DISTINCT "{col_name}") FROM "{table_name}"').fetchone()[0]
        if n > max_distinct:
            return None
        rows = conn.execute(f'SELECT DISTINCT "{col_name}" FROM "{table_name}" ORDER BY 1').fetchall()
        values = ", ".join(f"'{row[0]}'" for row in rows if row[0] is not None)
        return f"-- {col_name} values: {values}"

    if col_type in DATE_TYPES:
        lo, hi = conn.execute(f'SELECT MIN("{col_name}"), MAX("{col_name}") FROM "{table_name}"').fetchone()
        return f"-- {col_name} range: '{lo}' to '{hi}'"

    return None

def find_pk_candidates(conn, tables_info):
    pks = []
    for table, cols in tables_info.items():
        total = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        for col, type_ in cols:
            unique = conn.execute(f'SELECT COUNT(DISTINCT "{col}") FROM "{table}"').fetchone()[0]
            if unique == total:
                pks.append((table, col, type_))
    return pks


def containment(conn, fk_table, fk_col, pk_table, pk_col):
    total = conn.execute(f'SELECT COUNT(DISTINCT "{fk_col}") FROM "{fk_table}"').fetchone()[0]
    found = conn.execute(f'''
        SELECT COUNT(DISTINCT f."{fk_col}")
        FROM "{fk_table}" f
        JOIN "{pk_table}" p ON f."{fk_col}" = p."{pk_col}"
    ''').fetchone()[0]
    return found / total if total else 0


def names_match(fk_col, pk_col):
    return fk_col == pk_col or fk_col.endswith("_" + pk_col)


def find_relationships(conn, min_ratio=0.95):
    tables_info = get_tables_info(conn)
    relationships = []
    for pk_table, pk_col, pk_type in find_pk_candidates(conn, tables_info):
        for fk_table, cols in tables_info.items():
            if fk_table == pk_table:
                continue
            for fk_col, fk_type in cols:
                if fk_type != pk_type or not names_match(fk_col, pk_col):
                    continue
                if containment(conn, fk_table, fk_col, pk_table, pk_col) >= min_ratio:
                    relationships.append((fk_table, fk_col, pk_table, pk_col))
    return relationships

def format_table(conn, table_name, columns):
    count = conn.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0]
    samples = conn.execute(f'SELECT * FROM "{table_name}" LIMIT 3').fetchall()
    cols = ", ".join(f'"{name}" {type_}' for name, type_ in columns)
    lines = [f'CREATE TABLE "{table_name}" ({cols});', f"-- {count} rows", "-- Sample rows:"]
    lines += [f"-- {row}" for row in samples]

    for name, type_ in columns:
        line = describe_column(conn, table_name, name, type_, 20)
        if line:
            lines.append(line)
            
    return "\n".join(lines)

def build_schema(conn):
    tables_info = get_tables_info(conn)
    tables = [format_table(conn, name, cols) for name, cols in tables_info.items()]
    schema = "Dialect: SQLite\n\n" + "\n\n".join(tables)

    relationships = find_relationships(conn)
    if relationships:
        rel_lines = [f"{fk_t}.{fk_c} -> {pk_t}.{pk_c}" for fk_t, fk_c, pk_t, pk_c in relationships]
        schema += "\n\nRelationships:\n" + "\n".join(rel_lines)

    return schema