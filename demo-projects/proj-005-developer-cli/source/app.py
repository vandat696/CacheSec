import json
import sys

from ci_report import feedback, inventory
from filters import visible
from manifest import largest
from results import failures
from runner import exit_code


def summary(payload):
    files = payload["files"]
    tests = payload["runs"]
    paths = visible([p for p, size in files])
    return {
        "largest": largest([e for e in files if e[0] in paths]),
        "failed": failures(tests),
        "status": exit_code(tests),
    }


def run(request):
    result = summary(request)
    result["files"] = inventory(request["files"])
    result["feedback"] = feedback(
        request["runs"], request.get("flags", []), request.get("threshold", 1000), result["failed"]
    )
    return result


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf8") as stream:
            request = json.load(stream)
    else:
        request = {
            "files": [["src/a.py", 42], ["lib/b.pyi", 8]],
            "runs": [["smoke", "pass", 500]],
            "flags": [],
            "threshold": 300,
        }
    result = run(request)
    print(json.dumps(result, ensure_ascii=False, indent=2))

    sys.exit(result["status"])
