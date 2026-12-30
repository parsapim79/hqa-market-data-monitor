"""Evaluate six synthetic price feeds at an explicit Unix second."""
import json
import math
import sqlite3
import sys
from pathlib import Path

ROUTES = [f"{venue}/{asset}" for venue in ("A", "B") for asset in ("BTC", "ETH", "SOL")]


def evaluate(rows, now, ttl=60):
    if type(now) is not int or type(ttl) is not int or ttl < 1:
        raise ValueError("Expected an integer clock and a positive integer TTL")
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE quotes(route TEXT PRIMARY KEY, stamp INTEGER, price REAL)")
        for row in rows:
            route, stamp, price = row["route"], row["timestamp"], row["price"]
            if route not in ROUTES or type(stamp) is not int:
                raise ValueError("Unknown feed or invalid timestamp")
            if type(price) not in (int, float) or not math.isfinite(price) or price <= 0:
                raise ValueError("Expected a positive finite price")
            db.execute("""INSERT INTO quotes VALUES(?,?,?)
                ON CONFLICT(route) DO UPDATE SET stamp=excluded.stamp, price=excluded.price
                WHERE excluded.stamp > quotes.stamp""", (route, stamp, price))
        stamps = dict(db.execute("SELECT route,stamp FROM quotes"))
    result = {}
    for route in ROUTES:
        if route not in stamps:
            result[route] = "missing"
            continue
        age = now - stamps[route]
        result[route] = "future" if age < 0 else "fresh" if age < ttl else "stale"
    return {"fresh": list(result.values()).count("fresh"), "expected": len(ROUTES), "feeds": result}


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("sample.json")
    print(json.dumps(evaluate(**json.loads(path.read_text(encoding="utf8"))), indent=2))
