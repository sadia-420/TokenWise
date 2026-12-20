"""Stores AI usage in SQLite, calculates cost and enforces limits."""
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

import pandas as pd

DB = Path(__file__).with_name("tokenwise.db")


class BudgetExceeded(Exception):
    pass


def run(sql, args=()):
    with closing(sqlite3.connect(DB)) as con, con:
        return con.execute(sql, args).fetchall()


def table(name):
    with closing(sqlite3.connect(DB)) as con:
        return pd.read_sql(f"SELECT * FROM {name}", con)


def setup():
    run("CREATE TABLE IF NOT EXISTS usage (time TEXT, project TEXT, feature TEXT,"
        " model TEXT, input_tokens INTEGER, output_tokens INTEGER, cost REAL)")
    run("CREATE TABLE IF NOT EXISTS prices (model TEXT PRIMARY KEY,"
        " input_price REAL, output_price REAL)")
    run("CREATE TABLE IF NOT EXISTS budgets (project TEXT PRIMARY KEY, monthly_usd REAL)")
    if not run("SELECT 1 FROM prices"):
        # SAMPLE prices in USD per 1 million tokens. Edit them in the dashboard.
        for row in [("model-small", 0.5, 2.0), ("model-medium", 1.5, 6.0),
                    ("model-large", 3.0, 15.0)]:
            set_price(*row)


def set_price(model, input_price, output_price):
    run("INSERT OR REPLACE INTO prices VALUES (?,?,?)", (model, input_price, output_price))


def set_budget(project, monthly_usd):
    run("INSERT OR REPLACE INTO budgets VALUES (?,?)", (project, monthly_usd))


def month_spend(project):
    month = datetime.now().strftime("%Y-%m")
    return run("SELECT COALESCE(SUM(cost),0) FROM usage WHERE project=? AND time LIKE ?",
               (project, month + "%"))[0][0]


def check_limit(project):
    """Call BEFORE an AI request. Raises if the monthly budget is used up."""
    budget = run("SELECT monthly_usd FROM budgets WHERE project=?", (project,))
    if budget and month_spend(project) >= budget[0][0]:
        raise BudgetExceeded(f"{project} has used its monthly budget")


def log_usage(project, feature, model, input_tokens, output_tokens, when=None):
    """Call AFTER an AI request."""
    price = run("SELECT input_price, output_price FROM prices WHERE model=?", (model,))
    if not price:
        raise ValueError(f"Add a price for '{model}' in the dashboard first")
    cost = (input_tokens * price[0][0] + output_tokens * price[0][1]) / 1_000_000
    run("INSERT INTO usage VALUES (?,?,?,?,?,?,?)",
        ((when or datetime.now()).isoformat(), project, feature, model,
         input_tokens, output_tokens, cost))
    return cost


setup()
