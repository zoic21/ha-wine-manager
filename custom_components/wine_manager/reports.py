"""Read the immutable movement log in the Home Assistant time zone."""

from datetime import datetime, timedelta

from .cellar import total


def report(data, now, period=None, direction="all", page=0, size=8):
    """Send only a page of movements or the past twelve monthly balances."""
    months = {}
    if period is None:
        first = now.date().replace(day=1)
        for _ in range(12):
            month = first.isoformat()[:7]
            months[month] = {"month": month, "in": 0, "out": 0}
            first = (first - timedelta(days=1)).replace(day=1)
    elif period == "current":
        period = str(now.year)

    available = set()
    rows = []
    count = 0
    for move in reversed(data["history"]):
        if "cancelled_at" in move:
            continue
        local = datetime.fromisoformat(move["date"]).astimezone(now.tzinfo)
        day = local.date().isoformat()
        month = day[:7]
        sense = "in" if move["delta"] > 0 else "out"
        if period is None:
            if month in months:
                months[month][sense] += abs(move["delta"])
            continue

        available.add(month)
        if period != "all" and not month.startswith(period):
            continue
        if direction not in ("all", sense):
            continue
        # Keep only the requested page, or the last one if an undo removed it.
        if count // size <= page:
            if len(rows) == size:
                rows.clear()
            rows.append((day, move))
        count += 1

    if period is None:
        # Work back from the live stock, including stock that predates the chart.
        stock = total(data)
        for balance in months.values():
            balance["stock"] = stock
            stock += balance["out"] - balance["in"]
        return {"months": list(reversed(months.values()))}

    page = min(page, max(0, (count - 1) // size))
    return {
        "period": period,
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
                **({"price": move["price"]} if "price" in move else {}),
            }
            for day, move in rows
        ],
    }
