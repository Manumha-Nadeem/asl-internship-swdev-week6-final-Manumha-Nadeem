"""
Serialization helpers.

Repository methods return sqlite3.Row objects. Flask's jsonify() can't
serialize those directly, so every service converts rows to plain dicts
through these helpers before handing data to the routes layer.
"""


def row_to_dict(row):
    if row is None:
        return None
    return dict(row)


def rows_to_list(rows):
    return [dict(row) for row in rows]
