"""TV Line: расчёты и план операций. Никаких записей в TradingView."""
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from math import hypot, isfinite
from statistics import median
import re

COLORS = {"forecast": "#089981", "call": "#3179F5", "put": "#F7525F"}
GROUPS = {"forecast": "Прогнозы", "call": "CALL", "put": "PUT"}
TITLES = {"min": "Мин", "median": "Мед", "mean": "Ср", "max": "Макс"}
SIDES = ("call", "put")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(value):
    text = re.sub(r"[\s\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", str(value))
    require(re.fullmatch(r"\d+(?:[.,]\d+)?", text), f"Не число: {value!r}")
    result = float(text.replace(",", "."))
    require(isfinite(result), "Число вне диапазона")
    return result


def contracts(value):
    if value in ("-", "–", "—"):
        return 0  # только после подтверждения загрузки
    text = str(value).strip().upper()
    multiplier = {"K": 1000, "К": 1000, "M": 1000000, "М": 1000000}.get(text[-1:])
    if multiplier:
        return round(number(text[:-1]) * multiplier)
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+", text):
        text = text.replace(",", "")
    v = number(text)
    require(v.is_integer(), "Неоднозначный объём")
    return int(v)


def snap(value, tick):
    step = Decimal(str(tick))
    require(step > 0, "Нет шага цены")
    units = (Decimal(str(number(value))) / step).quantize(Decimal(1), ROUND_HALF_UP)
    require(units > 0, "Нет цены")
    return float(units * step)


def line(key, price, text, width):
    kind = key.split(":")[0]
    return dict(key=key, price=price, text=text, width=width, color=COLORS[kind],
                textColor=COLORS[kind], group=GROUPS[kind], locked=True)


def forecast_targets(market, indicator):
    """Read TV Line GT by title, never by plot order or a previous ticker."""
    if indicator is None:
        return market.get("targets") or {}
    require(indicator.get("success") is True and indicator.get("symbol") == market["symbol"]
            and indicator.get("currency") == market["currency"], "Чужой инструмент или валюта TV Line GT")
    names = {"Минимум": "min", "Медиана": "median", "Средняя": "mean",
             "Максимум": "max", "База": "base"}
    values = indicator.get("values")
    last = (values[-1] if values else indicator["last_values"])["plots"]
    return {names[p["title"]]: last.get(p["id"]) for p in indicator["metainfo"]["plots"]
            if p["title"] in names}


def forecasts(market, decisions, today, previous, indicator=None):
    tick = market["tick"]
    spot = number(market["spot"])
    targets = forecast_targets(market, indicator)
    colors = {"up": "#089981", "down": "#F7525F", "neutral": "chart.fg_color"}
    colors.update(market.get("colors", {}))
    prices, result = {}, []
    for key, title in {**TITLES, "base": "База"}.items():
        if targets.get(key) in (None, "", "н/д"):
            continue
        raw = number(targets[key])
        prices[key] = snap(raw, tick)
        if key == "base":
            color, pct = "#808080", 100 * (spot - raw) / raw
        else:
            color = colors["up" if raw > spot else "down" if raw < spot else "neutral"]
            pct = 100 * (raw - spot) / spot
        result.append(dict(key="forecast:" + key, text=title, price=prices[key],
                           color=color, pct=round(pct, 2), readOnly=True,
                           style="dashed" if key == "base" else "solid"))
    # База не обязана попадать в диапазон целевых цен.
    if not TITLES.keys() <= prices.keys():
        return result
    require(all(prices["min"] <= prices[k] <= prices["max"] for k in TITLES),
            "Противоречивые границы прогноза")
    limit = len(result) + 3
    # Одна компания даёт один голос. Снятие цели не возвращает предыдущую.
    firms = {}
    for item in sorted(decisions or [], key=lambda x: x["date"]):
        age = (today - date.fromisoformat(item["date"])).days
        firm = " ".join(item["firm"].casefold().split())
        if firm and 0 <= age <= 180:
            firms[firm] = item
    votes, moves = [], []
    for item in firms.values():
        if not item.get("target") or item.get("currency", market["currency"]) != market["currency"]:
            continue
        target = snap(item["target"], tick)
        if not prices["min"] <= target <= prices["max"]:
            continue
        votes.append(target)
        if item.get("old") and (today - date.fromisoformat(item["date"])).days <= 60:
            old = snap(item["old"], tick)
            if old != target:
                moves.append((target, target > old))

    # Ценой группы служит опубликованная цель, а не среднее между целями.
    radius = max(tick, min(market["atr"] * .15, prices["median"] * .005))
    counts = Counter(votes)
    candidates = []
    for target, count in counts.items():
        near = [p for p in votes if abs(p - target) <= radius]
        shifted = Counter(up for p, up in moves if abs(p - target) <= radius)
        if max(shifted.values(), default=0) >= 3:
            label = "Пересм"
        elif count >= 2 and count == max(counts.values()):
            label = "Мода"
        elif len(near) >= 3:
            label = "Скопл"
        else:
            continue
        candidates.append((len(near), count, -abs(target - median(near)), target, label))
    old_median = previous.get("forecast:median")
    if old_median:
        prior = old_median["price"]
        if prior == prices["median"] and "forecast:prev" in previous:
            prior = previous["forecast:prev"]["price"]
        if abs(prior - prices["median"]) + 1e-10 >= max(2 * tick, .02 * prior):
            candidates.append((1, 0, 0, prior, "Пред.мед"))
    for _, _, _, price, label in sorted(candidates, reverse=True):
        if len(result) >= limit:
            break
        if any(abs(x["price"] - price) <= radius for x in result):
            continue
        identity = "prev" if label == "Пред.мед" else f"extra:{price}"
        result.append(dict(key="forecast:" + identity, price=price, text=label, readOnly=True))
    return result


def bucket(days):
    require(0 <= days <= 365, "Экспирация вне годового окна")
    return next(end for end in (7, 30, 90, 365) if days <= end)


def series_from_map(raw, grid, symbol, today, tick):
    require(raw.get("loaded") is True and raw.get("period") == "1y" and
            raw.get("sides") == ["call", "put"] and raw.get("allStrikes") is True,
            "Нужна полная годовая карта CALL и PUT")
    dates = []
    for header in raw["dates"]:
        ticker, root, day = header.split(";")
        require(ticker == symbol and root == symbol.split(":")[1], "Чужая серия")
        dates.append(date.fromisoformat(day).isoformat())
    require(dates and len(dates) == len(set(dates)) and set(dates) == set(grid),
            "Неполный набор экспираций")
    strikes = set()
    data = defaultdict(list)
    for row in raw["rows"]:
        require(len(row) == 1 + 2 * len(dates), "Неполная строка карты")
        price = number(row[0])
        require(price == snap(price, tick) and price not in strikes, "Повтор или неточный страйк")
        strikes.add(price)
        for i, day in enumerate(dates):
            for j, side in enumerate(SIDES):
                volume = contracts(row[1 + 2*i + j])
                if price in grid[day][side]:
                    data[day, side].append((price, volume))
                else:
                    require(not volume, f"Страйк {price} отсутствует в серии {day}")
    expected = set().union(*(s for pair in grid.values() for s in pair.values()))
    require(expected and strikes == expected, "Неполный набор страйков")
    for (day, side), rows in data.items():
        days = (date.fromisoformat(day) - today).days
        yield day, side, days, bucket(days), sorted(rows)


def local_peaks(rows, *, group_ties=False):
    # Равные соседние вершины представляют одно скопление. Не сливать через разрыв сетки.
    skip_through = -1
    for i, (price, volume) in enumerate(rows):
        if i <= skip_through:
            continue
        if volume < 100:
            continue
        right = i
        gaps = [rows[k][0] - rows[k-1][0] for k in range(max(1, i-2), min(len(rows), i+3))]
        if not gaps:
            continue
        max_gap = 1.5 * median(gaps)
        while (right + 1 < len(rows) and rows[right+1][1] == volume
               and rows[right+1][0] - rows[right][0] <= max_gap):
            right += 1
        skip_through = right
        before = rows[max(0, i-2):i]
        after = rows[right+1:right+3]
        if not before or not after or max(before[-1][1], after[0][1]) >= volume:
            continue
        # У близких по величине пиков оценивать фон за краем скопления.
        if len(before) == 2 and before[-1][1] >= .8 * volume and price - before[-1][0] <= max_gap:
            before = rows[max(0, i-3):i-1]
        if len(after) == 2 and after[0][1] >= .8 * volume and after[0][0] - rows[right][0] <= max_gap:
            after = rows[right+2:right+4]
        neighbors = [v for _, v in before + after]
        ratio = volume / max(1, median(neighbors))
        if ratio >= (3 if len(neighbors) == 4 else 6):
            strikes = tuple(k for k, _ in rows[i:right+1]) if group_ties else price
            yield strikes, volume, ratio


def short_volume(v):
    if v < 1000:
        return str(v)
    thousands = (Decimal(v) / 1000).quantize(Decimal(".01"), ROUND_HALF_UP)
    return format(thousands, "f").rstrip("0").rstrip(".").replace(".", ",") + "K"


def option_text(hits):
    dates = [date.fromisoformat(x["date"]) for x in hits]
    fmt = "%d.%m" if len({(d.day, d.month) for d in dates}) == len(dates) else "%d.%m.%y"
    return " · ".join(f"{d:{fmt}} - {short_volume(x['volume'])}" for d, x in zip(dates, hits))


def options(market, raw, grid, today, oi, last_oi):
    series = list(series_from_map(raw, grid, market["symbol"], today, market["tick"]))
    maxima = defaultdict(int)
    totals = Counter()
    for _, side, _, period, rows in series:
        maxima[side, period] = max(maxima[side, period], max(v for _, v in rows))
        totals[side] += sum(v for _, v in rows)
    # Период нужен для поиска. Толщину определяет общий максимум одной акции.
    bold_floor = max(3000, .60 * max(maxima.values()))
    thresholds = {}
    for side in SIDES:
        adaptive = min(200, max(100, .05 * totals[side]))
        side_peak = max(maxima[side, end] for end in (7, 30, 90, 365))
        thresholds[side] = max(adaptive, .15 * side_peak, .03 * totals[side])

    candidates = []
    support = defaultdict(int)
    for day, side, _, period, rows in series:
        total = sum(v for _, v in rows)
        for strikes, volume, ratio in local_peaks(rows, group_ties=True):
            relative = volume / maxima[side, period]
            share = volume / total
            if relative < .10 and not (volume >= 500 and share >= .25):
                continue
            if share < .03 and relative < .30:
                continue
            strong = volume >= bold_floor and share >= .25 and ratio >= 6
            candidates.append((side, strikes, dict(date=day, volume=volume, strong=strong)))
            if len(strikes) == 1:
                key = side, strikes[0]
                support[key] = max(support[key], volume)

    # На плато выбрать реальный страйк с подтверждением другой датой, затем ближайший.
    spot, atr = market["spot"], market["atr"]
    groups = defaultdict(list)
    for side, strikes, hit in candidates:
        price = max(strikes, key=lambda k: (support[side, k], -abs(k - spot)))
        groups[side, price].append(hit)

    ranked = []
    for (side, price), hits in groups.items():
        hits.sort(key=lambda h: h["date"])
        by_volume = sorted(hits, key=lambda h: -h["volume"])
        peak = by_volume[0]
        score = peak["volume"]
        if len(hits) > 1:
            score += .5 * by_volume[1]["volume"]
        distance = abs(price - spot) / atr
        score /= hypot(1, distance / 4)
        if distance <= 1.5:
            score *= 1.4
        if score < thresholds[side]:
            continue

        # OI разрешает ничью, но не превращает слабый объём в суперуровень.
        ident = f"{peak['date']}:{side}:{price}"
        interest = oi.get(ident, 0)
        change = interest - last_oi[ident] if ident in oi and ident in last_oi else 0
        exceptional = any(h["strong"] for h in hits)
        item = line(f"{side}:{price}", price, option_text(hits), 3 if exceptional else 2)
        item["dates"] = [h["date"] for h in hits]
        item["volumes"] = [h["volume"] for h in hits]
        ranked.append(((exceptional, score, interest, change, -distance), item))

    result = []
    for _, item in sorted(ranked, key=lambda pair: pair[0], reverse=True):
        # CALL и PUT на одной цене не занимают два разных ценовых уровня.
        if any(0 < abs(item["price"] - other["price"]) < .5 * atr - 1e-10 for other in result):
            continue
        result.append(item)
    return result
