"""Isolated candidate execution. Supply source text and inputs, never expected answers."""

import json
import subprocess

PYTHON = """
import json, sys
data = json.load(sys.stdin)
scope = {}
exec(data["code"], scope)
print(json.dumps([scope[k](*args) for k, args in data["calls"]], allow_nan=False))
"""
JAVASCRIPT = """
const data = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const mod = {exports:{}};
new Function("module","exports",data.code)(mod,mod.exports);
const results = data.calls.map(([name,args])=>mod.exports[name](...args));
if (results.some(x => x === undefined || typeof x === "number" && !Number.isFinite(x))) {
  throw Error("Invalid output");
}
console.log(JSON.stringify(results));
"""
SQL = """
import json, sys, sqlite3
data = json.load(sys.stdin)
output = []
for rows in data["fixtures"]:
    db = sqlite3.connect(":memory:")
    db.execute(data["schema"])
    db.executemany('INSERT INTO ' + data['table'] + ' VALUES (?,?)', rows)
    db.execute("PRAGMA query_only=1")
    db.set_authorizer(lambda op,*a: 0 if op in (sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION,sqlite3.SQLITE_RECURSIVE) else 1)
    output.append(db.execute(data["code"]).fetchmany(100))
print(json.dumps(output,allow_nan=False))
"""


MODULES = """
import copy, importlib, json, sys
from pathlib import Path

data = json.load(sys.stdin)
root = Path("/results/source")
root.mkdir()
for name, body in data["modules"].items():
    if not name.isidentifier():
        raise ValueError("INVALID_MODULE")
    (root / (name + ".py")).write_text(body, encoding="utf8")
sys.path.insert(0, str(root))
answers = {}
for key, cases in data["calls"].items():
    module, function = key.split(".")
    run = getattr(importlib.import_module(module), function)
    original = copy.deepcopy(cases)
    answers[key] = [run(*args) for args in cases]
    if original != cases:
        raise ValueError("MUTATED_INPUT")
print(json.dumps(answers, allow_nan=False))
"""


def command(lang):
    if lang == "modules":
        return ["python", "-I", "-B", "-S", "-c", MODULES]
    if lang == "js":
        return ["node", "-e", JAVASCRIPT]
    if lang in ("py", "sql"):
        return ["python", "-I", "-S", "-c", SQL if lang == "sql" else PYTHON]
    raise ValueError("UNKNOWN_RUNTIME")


class DockerJudge:
    """No host mounts, secrets, network or image pulls. Pin local image IDs per run."""

    def __init__(self, *, python_only=False):
        self.images = {}
        for key, tag in (("py", "python:3.12-slim"), ("js", "node:24-slim")):
            if key == "js" and python_only:
                continue
            self.images[key] = subprocess.check_output(
                ["docker", "image", "inspect", tag, "--format", "{{.Id}}"], text=True, timeout=15
            ).strip()
        self.images["sql"] = self.images["py"]
        self.images["modules"] = self.images["py"]

    def __call__(self, lang, payload):
        args = [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "--interactive",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=32",
            "--memory=192m",
            "--cpus=1",
            "--user=65534:65534",
            "--ulimit",
            "cpu=3:4",
            "--ulimit",
            "fsize=65536:65536",
            "--tmpfs",
            "/results:rw,nosuid,nodev,noexec,size=1m,mode=1777",
            "--log-driver=none",
            self.images[lang],
            "sh",
            "-c",
            'timeout -k 1 5 "$@" > /results/out && cat /results/out',
            "judge",
            *command(lang),
        ]
        proc = subprocess.run(
            args,
            input=json.dumps(payload).encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=20,
        )
        if proc.returncode in (125, 126, 127):
            raise RuntimeError("JUDGE_UNAVAILABLE")
        if proc.returncode in (124, 137, 152):
            raise TimeoutError("JUDGE_TIMEOUT")
        if proc.returncode:
            return None
        try:
            return json.loads(proc.stdout)
        except (ValueError, RecursionError):
            return None
