import pandas as pd
from database import query

def frame(sql, params=()):
    rows = query(sql, params)
    return pd.DataFrame([dict(r) for r in rows])

def money(value):
    return f"₹{float(value or 0):,.2f}"
