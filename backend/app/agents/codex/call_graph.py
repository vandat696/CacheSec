"""Canonicalize complete, unambiguous call/result pairs without dropping their links."""

import copy


def canonical_call_graph(value: dict) -> dict:
    items = value.get("input")
    if not isinstance(items, list) or len(items) > 256:
        return value
    calls, results = {}, set()
    types = {"function_call": "function_call_output", "custom_tool_call": "custom_tool_call_output"}
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            return value
        kind = item.get("type")
        if not isinstance(kind, str):
            return value
        if kind in types:
            identifier = item.get("call_id")
            if not isinstance(identifier, str) or not identifier or identifier in calls:
                return value
            calls[identifier] = (index, types[kind])
        elif kind in types.values():
            identifier = item.get("call_id")
            if not isinstance(identifier, str):
                return value
            if identifier not in calls or identifier in results or calls[identifier][1] != kind:
                return value
            results.add(identifier)
        elif kind not in {"message", "additional_tools"}:
            return value  # Opaque reasoning/unknown records may contain additional references.
    if not calls or results != calls.keys():
        return value
    # An ID mentioned in text, code, source, metadata or unknown fields is semantic: keep it.
    other = copy.deepcopy(value)
    for item in other["input"]:
        if item.get("type") in {*types, *types.values()}:
            item.pop("call_id", None)

    def references(node):
        if isinstance(node, str):
            return any(identifier in node for identifier in calls)
        if isinstance(node, dict):
            return any(references(key) or references(item) for key, item in node.items())
        if isinstance(node, list):
            return any(references(item) for item in node)
        return False

    if references(other):
        return value
    result = copy.deepcopy(value)
    mapping = {identifier: f"cachesec-call-{index}" for index, identifier in enumerate(calls)}
    for item in result["input"]:
        if item.get("type") in {*types, *types.values()}:
            item["call_id"] = mapping[item["call_id"]]
    return result
