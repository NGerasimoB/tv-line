"""Сопоставление и размещение штатных линий. Результат исполняет агент через UI."""
from collections import defaultdict
import re

from levels import COLORS, GROUPS, SIDES, TITLES, number, require, snap


ARCHIVE = "Архив"
OLD = {"Минимум": "min", "Медиана": "median", "Средняя": "mean", "Максимум": "max"}
FORECAST_NAMES = {**OLD, **{v: k for k, v in TITLES.items()}}
ENTRY = r"\d{2}\.\d{2}(?:\.\d{2,4})?\s*(?:[-:]\s*|\s+)\d[\d\s.,]*[KКMМ]?"
SHORT = re.compile(ENTRY + r"(?:\s*[·|]\s*" + ENTRY + ")*", re.I)
STYLE = ("price", "text", "color", "textColor", "width", "locked", "group", "align", "vertical")


def existing_key(obj):
    text = obj["text"].strip()
    color = obj["color"].upper()
    tag = obj.get("tag", "")
    if re.fullmatch(r"TVL2:(?:forecast:(?:min|median|mean|max|prev|extra:[\d.]+)|(?:call|put):[\d.]+)", tag):
        return tag[5:]
    name = text.removeprefix("Прогноз: ").strip()
    if name in FORECAST_NAMES and color == COLORS["forecast"]:
        return "forecast:" + FORECAST_NAMES[name]
    full = re.fullmatch(r"Опционы:\s*(CALL|PUT)\s+([\d.,]+)\s*\|.+", text, re.I)
    for side in SIDES:
        if color != COLORS[side]:
            continue
        price = number(obj["price"])
        old = full and full[1].lower() == side and number(full[2]) == price
        if old or SHORT.fullmatch(text):
            return f"{side}:{price}"
    return None


def source(key):
    return "forecast" if key.startswith("forecast:") else "options"


def arrange(lines, fixed, gap):
    """Убираем наложения перемещением текста, никогда не двигая цену."""
    used = defaultdict(list)
    for obj in fixed:
        if obj.get("group") == ARCHIVE:
            continue
        used[obj.get("align", "left")].append((obj["price"], obj.get("vertical", "bottom")))
    crowded = []
    for item in sorted(lines, key=lambda x: (source(x["key"]) == "forecast", -x["width"], x["price"])):
        side = item["key"].split(":")[0]
        verticals = {"call": ["top"], "put": ["bottom"]}.get(side, ["bottom", "top"])
        lanes = [(a, v) for a in ("left", "right", "center") for v in verticals]

        def conflicts(lane):
            align, vertical = lane
            y = item["price"] + (gap/2 if vertical == "top" else -gap/2)
            return sum(abs(y - (p + (gap/2 if v == "top" else -gap/2))) < .99*gap
                       for p, v in used[align])

        chosen = min(lanes, key=conflicts)
        if conflicts(chosen):
            crowded.append(item["key"])
        item["align"], item["vertical"] = chosen
        used[chosen[0]].append((item["price"], chosen[1]))
    return crowded


def reconcile(desired, existing, scopes, mode, gap, keep_extras=False):
    # Никогда не создавать, не обновлять и не удалять разметку прогноза.
    scopes = [scope for scope in scopes if scope != "forecast"]
    if not scopes:
        return dict(operations=[], ambiguous=[], crowded=[])
    desired = {key: obj for key, obj in desired.items() if source(key) in scopes}
    by_key = defaultdict(list)
    fixed = []
    for obj in existing:
        key = existing_key(obj)
        if key and source(key) in scopes:
            by_key[key].append(obj)
        else:
            fixed.append(obj)
    changes, blocked, movable = [], [], []
    for key in sorted(set(desired) | set(by_key)):
        same = by_key[key]
        item = desired.get(key)
        if not same:
            if mode != "clean":
                movable.append(item)
                changes.append({"op": "create", "line": item})
            continue
        current = same[0]
        tagged = current.get("tag") == "TVL2:" + key
        if len(same) != 1 or (not tagged and current.get("legacyConfirmed") is not True):
            blocked.append(key)
            fixed.extend(same)
            continue
        kind = key.split(":")[0]
        archived = kind in SIDES and current.get("group") == ARCHIVE
        if mode == "update" and kind in SIDES and not item:
            if archived and current.get("groupHidden", True):
                continue
            if (current.get("group") not in (None, "", GROUPS[kind], ARCHIVE)
                    or current["color"].upper() != COLORS[kind]):
                blocked.append(key)
                continue
            changes.append({"op": "archive", "id": current["id"], "key": key,
                            "tag": "TVL2:" + key, "group": ARCHIVE, "groupHidden": True})
        elif mode == "clean" and not item:
            if not tagged or (keep_extras and source(key) == "forecast"):
                fixed.append(current)
                continue
            if (not archived and current.get("group") != GROUPS[kind]) or current["color"].upper() != COLORS[kind]:
                blocked.append(key)
                continue
            changes.append({"op": "delete", "id": current["id"], "key": key})
        elif item and (mode == "update" or (mode == "mark" and archived)):
            movable.append(item)
        else:
            fixed.append(current)
    crowded = arrange(movable, fixed, gap)
    for item in movable:
        key = item["key"]
        item["tag"] = "TVL2:" + key
        if by_key[key]:
            obj = by_key[key][0]
            if source(key) == "options" and obj.get("group") == ARCHIVE:
                changes.append({"op": "restore", "id": obj["id"], "line": item})
            elif any(obj.get(k) != item[k] for k in (*STYLE, "tag")):
                changes.append({"op": "update", "id": obj["id"], "line": item})
    return dict(operations=changes, ambiguous=blocked, crowded=crowded)


def paste_offset(expected, pasted, tick):
    """Сравниваем только вновь вставленные объекты, не строки по номеру в дереве."""
    require(len(expected) == len(pasted) > 0, "Вставлена не вся группа")
    def sort_key(row):
        return row["text"], row["color"].upper(), row["price"]
    shifts = set()
    for target, actual in zip(sorted(expected, key=sort_key), sorted(pasted, key=sort_key)):
        require(target["text"] == actual["text"] and target["color"] == actual["color"].upper()
                and target["width"] == actual["width"] and actual["locked"] is True
                and target["textColor"] == actual["textColor"].upper(),
                "Не удалось опознать вставленные линии")
        shifts.add(round(target["price"] - actual["price"], 10))
    if len(shifts) != 1:
        return {"individual": True}
    shift = shifts.pop()
    return {"shift": shift, "individual": len(expected) == 1 or abs(shift / tick - round(shift / tick)) > 1e-6}


def matches(lines, gt, market):
    tol = max(market["tick"], min(.1 * market["atr"], .005 * market["spot"]))
    levels = [(item["key"], item["price"], item["price"]) for item in lines]
    for obj in gt:
        if obj.get("confirmed") is not True or obj.get("symbol") != market["symbol"]:
            continue
        low = snap(obj["price"], market["tick"])
        high = snap(obj.get("high", low), market["tick"])
        require(low <= high, "Неверные границы GT")
        levels.append(("GT:" + obj["source"], low, high))
    found = []
    for i, (name, low, high) in enumerate(levels[:len(lines)]):
        for other, a, b in levels[i+1:]:
            if name.split(":")[0] == other.split(":")[0]:
                continue
            delta = max(0, low - b, a - high)
            if delta <= tol + 1e-10:
                found.append({"pair": [name, other], "prices": [low, a if a == b else [a, b]],
                              "pct": round(delta / low * 100, 4)})
    return {"tolerance": tol, "matches": found}
