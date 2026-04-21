def test_schema_tables(conn):
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )}
    assert {"classes", "students", "sessions", "attendance"} <= tables
