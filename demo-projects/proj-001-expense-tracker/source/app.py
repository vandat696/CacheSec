import json
import sys

from budget import warning
from display import money
from history import recent
from ledger import balance
from reports import by_category, largest_group
from statement import select_period, statement


def dashboard(entries, limit):
    totals = by_category(entries)
    return {
        "balance": money(balance(entries)),
        "largest": largest_group(totals),
        "warning": warning(sum(totals.values()), limit),
        "recent": recent(entries),
    }


def run(request):
    entries = select_period(request["entries"], request["as_of"], request["cutoff"])
    report = statement(entries, request["limit"], request["as_of"], request["cutoff"])
    return {"summary": dashboard(entries, request["limit"]), "period": report}


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf8") as stream:
            request = json.load(stream)
    else:
        request = {
            "as_of": "2025-04-15",
            "cutoff": 5,
            "limit": 500000,
            "entries": [
                {
                    "id": "a",
                    "amount": 50000,
                    "kind": "out",
                    "day": "2025-04-05",
                    "wallet": "cash",
                    "category": "food",
                    "status": "posted",
                },
                {
                    "id": "b",
                    "amount": 5000,
                    "kind": "out",
                    "day": "2025-04-15",
                    "wallet": "cash",
                    "category": "food",
                    "status": "posted",
                },
            ],
        }
    result = run(request)
    print(json.dumps(result, ensure_ascii=False, indent=2))
