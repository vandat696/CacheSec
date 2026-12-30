import json
import sys

from columns import rename
from csv_input import headers, read_row
from nulls import normalize
from quality import profile
from validation import bad_rows


def import_table(lines, mapping):
    keys = headers(read_row(lines[0]))
    rows = [read_row(line) for line in lines[1:]]
    invalid = bad_rows(rows, len(keys))
    clean = [
        rename(dict(zip(keys, map(normalize, r))), mapping) for r in rows if len(r) == len(keys)
    ]
    return {"rows": clean, "errors": invalid}


def run(request):
    lines = request["lines"]
    table = import_table(lines, request["mapping"])
    table["profile"] = profile(lines, table["rows"], request["required"], request["size"])
    return table


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf8") as stream:
            request = json.load(stream)
    else:
        request = {
            "lines": ["id,name", "1,An", "2,Bình", "3,NA"],
            "mapping": {"id": "id", "name": "customer"},
            "required": ["customer"],
            "size": 2,
        }
    result = run(request)
    print(json.dumps(result, ensure_ascii=False, indent=2))
