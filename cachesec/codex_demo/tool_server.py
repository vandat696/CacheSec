"""Minimal stdio MCP adapter. Only two read-only tools on an in-memory synthetic profile."""

import json
import sys

from fixture import FILES, SYMBOL  # Executed by absolute script path in a separate process.


def tool(name: str, description: str, field: str, values: list[str]) -> dict:
    return {
        "name": name,
        "description": description,
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "openWorldHint": False,
            "idempotentHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {field: {"type": "string", "enum": values}},
            "required": [field],
            "additionalProperties": False,
        },
    }


TOOLS = [
    tool("search_definition", "Find files defining the named function.", "symbol", [SYMBOL]),
    tool("read_file", "Read one file from the current source profile.", "path", list(FILES)),
]


def call_tool(name, args):
    if name == "search_definition" and args == {"symbol": SYMBOL}:
        return [path for path, source in FILES.items() if f"def {SYMBOL}(" in source]
    if name == "read_file" and isinstance(args, dict) and set(args) == {"path"}:
        path = args["path"]
        if isinstance(path, str) and path in FILES:
            return FILES[path]
    raise ValueError("Unsupported tool or arguments")


def dispatch(method, params):
    if method == "initialize":
        return {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "cachesec-fixture", "version": "1"},
        }
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "ping":
        return {}
    if method == "tools/call":
        try:
            data = call_tool(params.get("name"), params.get("arguments"))
        except ValueError:
            return {"isError": True, "content": [{"type": "text", "text": "Out of scope"}]}
        return {"content": [{"type": "text", "text": json.dumps(data)}]}
    raise KeyError(method)


def main():
    for line in sys.stdin:
        message = json.loads(line)
        if "id" not in message:
            continue
        reply = {"jsonrpc": "2.0", "id": message["id"]}
        try:
            reply["result"] = dispatch(message.get("method"), message.get("params", {}))
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Unknown method"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
