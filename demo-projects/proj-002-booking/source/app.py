import json
import sys

from availability import overlap, valid
from calendar_view import room_schedule
from occupancy import occupied, utilization
from reception import quote, shift


def desk(rows, room, start, end):
    local = [r for r in rows if r[1] == room]
    conflicts = [r[0] for r in local if r[4] != "cancelled" and overlap(start, end, r[2], r[3])]
    return {
        "can_book": valid(start, end) and not conflicts,
        "schedule": room_schedule(rows, room),
        "load": utilization(occupied(local), 1440),
    }


def run(request):
    room, start, end = request["room"], request["start"], request["end"]
    result = desk(request["rows"], room, start, end)
    result["quote"] = quote(start, end, request["hourly"], request["guests"], request["notice"])
    result["shift"] = shift(request["rows"], room, start, end)
    return result


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf8") as stream:
            request = json.load(stream)
    else:
        request = {
            "room": "A",
            "start": 540,
            "end": 600,
            "guests": 5,
            "hourly": 250000,
            "notice": 15,
            "rows": [["R1", "A", 480, 540, "paid"], ["R2", "B", 530, 650, "held"]],
        }
    result = run(request)
    print(json.dumps(result, ensure_ascii=False, indent=2))
