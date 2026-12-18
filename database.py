import sqlite3
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path("data/canteen.db")

def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS menu_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL CHECK(price >= 0),
            stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
            description TEXT DEFAULT '',
            available INTEGER NOT NULL DEFAULT 1,
            dataset TEXT NOT NULL DEFAULT 'demo'
        );
        CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer TEXT DEFAULT 'Walk-in',
            created_at TEXT NOT NULL,
            status TEXT NOT NULL,
            total REAL NOT NULL DEFAULT 0,
            dataset TEXT NOT NULL DEFAULT 'demo'
        );
        CREATE TABLE IF NOT EXISTS order_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            menu_item_id INTEGER,
            item_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            line_total REAL NOT NULL,
            dataset TEXT NOT NULL DEFAULT 'demo'
        );
        CREATE TABLE IF NOT EXISTS sales(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            sold_at TEXT NOT NULL,
            item_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            total REAL NOT NULL,
            dataset TEXT NOT NULL DEFAULT 'demo'
        );
        CREATE TABLE IF NOT EXISTS wastage(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            wasted_on TEXT NOT NULL,
            item_name TEXT NOT NULL,
            prepared REAL NOT NULL,
            sold REAL NOT NULL,
            wasted REAL NOT NULL,
            unit TEXT NOT NULL DEFAULT 'portions',
            reason TEXT NOT NULL,
            dataset TEXT NOT NULL DEFAULT 'demo'
        );
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        c.commit()

def query(sql, params=()):
    with get_conn() as c:
        return c.execute(sql, params).fetchall()

def execute(sql, params=()):
    with get_conn() as c:
        cur = c.execute(sql, params)
        c.commit()
        return cur.lastrowid

def seed_demo():
    from utils.sample_data import seed
    with get_conn() as c:
        count = c.execute("SELECT COUNT(*) FROM menu_items WHERE dataset='demo'").fetchone()[0]
        if count == 0:
            seed(c)

def restore_demo():
    from utils.sample_data import seed
    with get_conn() as c:
        c.execute("DELETE FROM sales WHERE dataset='demo'")
        c.execute("DELETE FROM wastage WHERE dataset='demo'")
        c.execute("DELETE FROM orders WHERE dataset='demo'")
        c.execute("DELETE FROM menu_items WHERE dataset='demo'")
        seed(c)
        c.commit()
