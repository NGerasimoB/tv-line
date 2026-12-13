"""TV Line 2.2. JSON in/out; the only writes are local progress and history."""
import json
from datetime import date, datetime, timezone
from pathlib import Path
from http.client import IncompleteRead
import re
import sqlite3
import sys
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from levels import SIDES, TITLES, contracts, forecasts, number, options, require
from plan import matches, paste_offset, reconcile, source

STATE = Path.home() / ".codex" / "tv-line" / "progress.sqlite"
SOURCES = {"forecast", "options"}


def scan(path, query):
    url = "https://scanner.tradingview.com/" + path
    req = Request(url, data=json.dumps(query).encode(), headers={"Content-Type": "application/json"})
    # Повторять можно только чтение; команд записи в макет здесь нет.
    for attempt in range(3):
        try:
            with urlopen(req, timeout=12) as res:
                reply = json.load(res)
            break
        except HTTPError as exc:
            if attempt == 2 or exc.code not in (408, 429, 500, 502, 503, 504):
                raise
            delay = exc.headers.get("Retry-After")
            if delay and (not delay.isdigit() or int(delay) > 5):
                raise
            sleep(int(delay) if delay else 1 + attempt)
        except (URLError, ConnectionError, TimeoutError, IncompleteRead, json.JSONDecodeError):
            if attempt == 2:
                raise
            sleep(.5 + attempt)
    require(not reply.get("error"), str(reply.get("error")))
    return reply


def quotes(symbols):
    fields = ["close", "minmov", "pricescale", "currency", "ATR", "price_target_low",
              "price_target_median", "price_target_average", "price_target_high"]
    out, errors = {}, {}
    for i in range(0, len(symbols), 50):
        batch = symbols[i:i+50]
        try:
            result = scan("america/scan", {"symbols": {"tickers": batch}, "columns": fields})
        except (OSError, IncompleteRead, ValueError) as exc:
            errors.update({s: str(exc) for s in batch})
            continue
        for row in result["data"]:
            symbol = row["s"]
            require(symbol in batch and symbol not in out, "Неожиданный ответ по инструменту")
            spot, move, scale, currency, atr, *targets = row["d"]
            if spot and move and scale and atr and currency:
                out[symbol] = dict(symbol=symbol, spot=spot, tick=move/scale,
                                   atr=atr, currency=currency, targets=dict(zip(TITLES, targets)))
    return {"markets": out, "missing": sorted(set(symbols) - set(out)), "errors": errors}


def contract_grid(symbol, today, currency):
    # В сканере объёмы OPRA могут быть null. Берём здесь только сетку контрактов.
    fields = ["expiration", "strike", "option-type", "root", "currency"]
    query = {"columns": fields, "index_filters": [{"name": "underlying_symbol", "values": [symbol]}],
             "filter2": {"operator": "and", "operands": [
                 {"expression": {"left": "type", "operation": "equal", "right": "option"}}]},
             "ignore_unknown_fields": False}
    rows = []
    total = None
    while total is None or len(rows) < total:
        query["range"] = [len(rows), len(rows) + 10000]
        result = scan("options/scan2?label-product=options-builder", query)
        if total is None:
            total = result["totalCount"]
        require(result["fields"] == fields and total == result["totalCount"] and result["symbols"],
                "Неполная сетка контрактов")
        rows.extend(result["symbols"])
    require(len(rows) == total, "Объём сетки изменился")
    grid = {}
    for row in rows:
        expiry, strike, side, root, unit = row["f"]
        d = date.fromisoformat(str(expiry))
        if not 0 <= (d - today).days <= 365:
            continue
        require(side in SIDES and root == symbol.split(":")[1] and currency == unit,
                "Нестандартная серия: нужна сверка доски")
        pair = grid.setdefault(d.isoformat(), {"call": set(), "put": set()})
        require(strike not in pair[side], "Неоднозначный контракт")
        pair[side].add(strike)
    require(grid, "Нет контрактов в годовом окне")
    return grid


def validate_scope(symbols, scopes, req):
    require(symbols and all(re.fullmatch(r"[A-Z0-9_]+:[A-Z0-9._-]+", s) for s in symbols),
            "Нужны биржа и тикер")
    require(scopes and len(scopes) == len(set(scopes)) and set(scopes) <= SOURCES, "Неверные источники")
    if "options" in scopes:
        require(set(symbols) <= set(req["bingx"]), "Тикер вне запрошенного списка BingX")


def previous(db, layout, symbol, scopes, depth=0):
    merged = {"lines": {}, "oi": {}, "sources": []}
    if db is not None:
        for scope in scopes:
            row = db.execute("SELECT payload FROM history WHERE layout=? AND symbol=? AND scope=? "
                             "ORDER BY rowid DESC LIMIT 1 OFFSET ?", (layout, symbol, scope, depth)).fetchone()
            if row:
                snapshot = json.loads(row[0])
                merged["sources"].append(scope)
                merged["lines"].update(snapshot["lines"])
                merged["oi"].update(snapshot["oi"])
    return merged


def changes(old, new):
    def fields(item, key):
        if not item:
            return None
        keys = ("price", "text", "color") if source(key) == "forecast" else ("price", "text", "width", "dates", "volumes")
        return {k: item[k] for k in keys if k in item}
    diff = {}
    for key in sorted(old.keys() | new.keys()):
        before, after = fields(old.get(key), key), fields(new.get(key), key)
        if before != after:
            diff[key] = [before, after]
    return diff


def calculate(req, scopes, prior, mode):
    symbol = req["symbol"]
    today = date.fromisoformat(req["asof"])
    market = req.get("market") or quotes([symbol])["markets"].get(symbol)
    require(market and market["symbol"] == symbol, "Нет свежих цен нужного инструмента")
    for field in ("spot", "tick", "atr"):
        require(number(market[field]) > 0, "Нет цены, шага или ATR")
    lines, oi = [], {}
    analysis = {}
    if "forecast" in scopes:
        lines += forecasts(market, req.get("decisions"), today, prior["lines"], req.get("indicator"))
        known = {item["key"] for item in lines}
        analysis["missing"] = [name for key, name in {**TITLES, "base": "База"}.items()
                               if "forecast:" + key not in known]
    if "options" in scopes:
        raw = req["map"]
        require(raw.get("loaded") is True, "Карта загружена не полностью")
        # Резервный источник сетки: подтверждённая доска по всем срокам и страйкам.
        if "board" in req:
            board = req["board"]
            require(board["symbol"] == symbol and board["loaded"] is True, "Неполная доска")
            grid = {d: {side: set(map(number, pair[side])) for side in SIDES}
                    for d, pair in board["series"].items()}
        else:
            grid = contract_grid(symbol, today, market["currency"])
        for day, side, strike, value in req.get("oi", []):
            price = number(strike)
            require(price in grid[day][side], "OI относится к другой серии")
            if value not in (None, "-", "–", "—"):
                oi[f"{day}:{side}:{price}"] = contracts(value)
        lines += options(market, raw, grid, today, oi, prior["oi"])
    if req.get("action") == "match":
        result = matches(lines, req.get("gt", []), market)
        if "forecast" in scopes:
            result.update(analysis, forecast={x["key"]: x for x in lines if source(x["key"]) == "forecast"})
        return result
    existing = req.get("existing", [])
    require(all(x.get("symbol") == symbol for x in existing), "Чужой инструмент в дереве")
    desired = {x["key"]: x for x in lines}
    gap = number(req.get("labelGap", max(market["tick"], market["atr"] * .12)))
    require(gap > 0, "Нет шага расположения подписей")
    result = reconcile(desired, existing, scopes, mode, gap, req.get("decisions") is None)
    return dict(result, lines=desired, oi=oi, date=req["asof"], **analysis)


def connect(write):
    if not write and not STATE.exists():
        return None
    if write:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(STATE)
        db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, payload TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS history (layout TEXT, symbol TEXT, scope TEXT, "
                   "payload TEXT, saved TEXT)")
        db.execute("BEGIN IMMEDIATE")
    else:
        db = sqlite3.connect(STATE.as_uri() + "?mode=ro", uri=True)
    return db


def progress(job):
    queue = job["queue"]
    current = queue[0] if queue else None
    pending = job["pending"].get(current)
    if pending and "forecast" in job["scopes"] and "missing" not in pending:
        pending = {"recalculate": True}
    return dict(job=job["id"], layout=job["layout"], mode=job["mode"], scopes=job["scopes"],
                symbol=current, remaining=len(queue), errors=job["errors"],
                interrupted=pending)


def execute(req, db):
    action = req.get("action", "preview")
    if action == "quotes":
        validate_scope(req["symbols"], ["forecast"], req)
        return quotes(list(dict.fromkeys(req["symbols"])))
    if action == "offset":
        return paste_offset(req["expected"], req["pasted"], req["tick"])
    if action in ("match", "changes", "preview"):
        scopes = req.get("scopes", ["forecast"])
        symbol, layout = req["symbol"], req.get("layout", "")
        validate_scope([symbol], scopes, req)
        prior = previous(db, layout, symbol, scopes)
        if action == "changes":
            old = previous(db, layout, symbol, scopes, 1)
            require(old["sources"] == prior["sources"] == scopes, "Нет двух сохранённых наблюдений")
            return changes(old["lines"], prior["lines"])
        return calculate(req, scopes, prior, "update")
    if action == "start":
        scopes = req.get("scopes", ["forecast"])
        queue = list(dict.fromkeys(req["symbols"]))
        validate_scope(queue, scopes, req)
        require(req["mode"] in ("mark", "update", "clean") and req["layout"], "Нет режима или макета")
        job = dict(id=uuid4().hex, layout=req["layout"], mode=req["mode"], scopes=scopes,
                   queue=queue, pending={}, errors={}, retried=[])
    else:
        if action == "resume" and not req.get("job"):
            jobs = [json.loads(row[0]) for row in db.execute("SELECT payload FROM jobs")] if db else []
            active = [j for j in jobs if j["layout"] == req["layout"] and j["queue"]]
            require(active, "Нет незавершённых очередей в этом макете")
            require(len(active) == 1, "Уточни запуск: " + ", ".join(j["id"] for j in active))
            return progress(active[0])
        row = db and db.execute("SELECT payload FROM jobs WHERE id=?", (req["job"],)).fetchone()
        require(row, "Нет такого запуска")
        job = json.loads(row[0])
        if action == "resume":
            return progress(job)
        symbol, layout, scopes = req["symbol"], job["layout"], job["scopes"]
        require(job["queue"] and job["queue"][0] == symbol and req["layout"] == layout,
                "Неверный макет, тикер или очередь")
        if action == "prepare":
            if "options" in scopes:
                require(req.get("treeLoaded") is True and "existing" in req, "Не прочитано дерево")
            ids = [obj["id"] for obj in req.get("existing", [])]
            require(len(ids) == len(set(ids)) and all(i is not None for i in ids),
                    "Неоднозначные идентификаторы объектов")
            require(symbol not in job["pending"] or req.get("reconciled") is True,
                    "Сначала сопоставь прерванные операции с деревом")
            snapshot = calculate(req, scopes, previous(db, layout, symbol, scopes), job["mode"])
            snapshot["ticket"] = uuid4().hex
            job["pending"][symbol] = snapshot
        elif action == "saved":
            snapshot = job["pending"][symbol]
            require("forecast" not in scopes or "missing" in snapshot, "Повтори prepare для старого плана")
            require(req["ticket"] == snapshot["ticket"] and req.get("confirmed") is True
                    and not snapshot["ambiguous"] and not snapshot["crowded"], "Нет подтверждения результата")
            for scope in scopes:
                data = {"lines": {k: v for k, v in snapshot["lines"].items() if source(k) == scope},
                        "oi": snapshot["oi"] if scope == "options" else {}}
                db.execute("INSERT INTO history VALUES(?,?,?,?,?)",
                           (layout, symbol, scope, json.dumps(data), datetime.now(timezone.utc).isoformat()))
            job["pending"].pop(symbol)
            job["queue"].pop(0)
            job["errors"].pop(symbol, None)
        elif action == "fail":
            job["queue"].pop(0)
            if symbol not in job["retried"]:
                job["retried"].append(symbol)
                job["queue"].append(symbol)
            else:
                job["errors"][symbol] = req["reason"]
        else:
            raise ValueError("Неизвестная команда")
    db.execute("INSERT OR REPLACE INTO jobs VALUES(?,?)", (job["id"], json.dumps(job)))
    return job["pending"][symbol] if action == "prepare" else progress(job)


def main():
    req = json.load(sys.stdin)
    db = connect(req.get("action") in ("start", "prepare", "saved", "fail"))
    try:
        result = execute(req, db)
        if db:
            db.commit()
        print(json.dumps(result, ensure_ascii=False))
    finally:
        if db:
            db.close()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, IncompleteRead, sqlite3.Error, ArithmeticError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False))
        sys.exit(1)
