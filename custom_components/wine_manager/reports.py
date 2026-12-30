"""Read the immutable movement log in the Home Assistant time zone."""

from datetime import datetime, timedelta

from .cellar import total


def movements(history, tz, tastings_for=None):
    """Share local dates and cancellation rules between both views."""
    for index in reversed(range(len(history))):
        move = history[index]
        if tastings_for is not None and (
            move["wine"] != tastings_for or "tasting" not in move
        ):
            continue
        if "cancelled_at" not in move:
            local = datetime.fromisoformat(move["date"]).astimezone(tz)
            sense = "in" if move["delta"] > 0 else "out"
            if move["action"] == "move":
                sense = "move"
            yield local.date().isoformat(), sense, move, index


def monthly_balances(data, now):
    months = {}
    first = now.date().replace(day=1)
    for _ in range(12):
        month = first.isoformat()[:7]
        months[month] = {"month": month, "in": 0, "out": 0}
        first = (first - timedelta(days=1)).replace(day=1)
    for day, sense, move, _ in movements(data["history"], now.tzinfo):
        month = day[:7]
        if month in months and sense != "move":
            months[month][sense] += abs(move["delta"])
    # Work back from the live stock, including stock that predates the chart.
    stock = total(data)
    for balance in months.values():
        balance["stock"] = stock
        stock += balance["out"] - balance["in"]
    return {"months": list(reversed(months.values()))}


def report(data, now, period=None, direction="all", page=0, size=8, tastings_for=None):
    """Return one page with its period totals, or twelve rolling stock balances."""
    if period is None:
        return monthly_balances(data, now)
    if period == "current":
        period = str(now.year)

    available = set()
    flow = {}
    rows = []
    count = 0
    for day, sense, move, index in movements(data["history"], now.tzinfo, tastings_for):
        month = day[:7]
        available.add(month)
        # Keep the whole year visible when selecting a month. Count bottles
        # before filtering rows by direction or page, in the same local time.
        if tastings_for is None and (period == "all" or month[:4] == period[:4]):
            bucket = month[:4] if period == "all" else month
            if bucket not in flow:
                flow[bucket] = {"in": 0, "out": 0}
            if sense != "move":
                flow[bucket][sense] += abs(move["delta"])
        if period != "all" and not month.startswith(period):
            continue
        if direction not in ("all", sense):
            continue
        # Keep only the requested page, or the last one if an undo removed it.
        if count // size <= page:
            if len(rows) == size:
                rows.clear()
            rows.append((day, move, index))
        count += 1

    page = min(page, max(0, (count - 1) // size))
    return {
        "period": period,
        **({"flow": flow} if tastings_for is None else {}),
        "year": str(now.year),
        "available": sorted(available, reverse=True),
        "page": page,
        "total": count,
        "items": [
            {
                "date": day,
                "wine": move["wine"],
                "rack": move["rack"],
                "action": move["action"],
                "delta": move["delta"],
                **({"movement": index} if move["action"] == "drink" else {}),
                **({"tasting": move["tasting"]} if "tasting" in move else {}),
                **(
                    {"destination": move["destination"]}
                    if "destination" in move
                    else {}
                ),
                **({"price": move["price"]} if "price" in move else {}),
            }
            for day, move, index in rows
        ],
    }
