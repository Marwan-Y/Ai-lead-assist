import sqlite3


def run_sql(sql, values=()):
    db = sqlite3.connect("leads.db")
    db.row_factory = sqlite3.Row
    rows = db.execute(sql, values).fetchall()
    db.commit()
    db.close()
    return [dict(row) for row in rows]