import json
import sys

from movements import apply
from purchases import reorder
from restock import audit_log, plan
from stock import available, shortage


def reconcile(book, slips, reservations, threshold):
    actual = apply(book, slips)
    free = available(actual, reservations)
    return {
        "free": free,
        "short": shortage(actual, reservations),
        "buy": reorder(free, threshold),
    }


def run(request):
    slips = request["slips"]
    actual = apply(request["stock"], slips)
    counted = request["counted"]
    return {
        "orders": plan(counted, request["damaged"], request["goals"], request["sizes"]),
        "audit": audit_log(actual, counted, slips),
        "book": reconcile(request["stock"], slips, request["reserved"], request["threshold"]),
    }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf8") as stream:
            request = json.load(stream)
    else:
        request = {
            "stock": {"A": 10},
            "slips": [["R1", "A", -2]],
            "counted": {"A": 8},
            "damaged": {"A": 1},
            "goals": {"A": 12},
            "sizes": {"A": 3},
            "reserved": {"A": 2},
            "threshold": 3,
        }
    result = run(request)
    print(json.dumps(result, ensure_ascii=False, indent=2))
