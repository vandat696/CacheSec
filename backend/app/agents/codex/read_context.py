"""Prove read availability from the actual tool-output items of a model request.

Only exact returned spans are recognized. Arbitrary JavaScript projections are not
reverse engineered, and a receipt alone never stands in for missing file contents.
"""

import hashlib
import json
from collections import OrderedDict
from dataclasses import dataclass

from app.agents.codex.source_read import merge_ranges, source_read


@dataclass(frozen=True)
class ReadSpan:
    evidence_id: str
    path: str
    digest: str
    start_line: int
    end_line: int


def output_texts(value, depth=0):
    """Unwrap JSON/text transport containers without evaluating their contents."""
    if depth > 6:
        return
    if isinstance(value, str):
        yield value
        candidates = [value]
        # Code-mode may surround its JSON output with runtime timing/header lines.
        candidates.extend(line for line in value.splitlines() if line.startswith(("{", "[", '"')))
        for candidate in candidates:
            try:
                parsed = json.loads(candidate)
            except (ValueError, RecursionError):
                continue
            if parsed != value:
                yield from output_texts(parsed, depth + 1)
    elif isinstance(value, dict):
        for item in value.values():
            yield from output_texts(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            yield from output_texts(item, depth + 1)


class ModelReadContext:
    def __init__(self, capacity=256):
        self.capacity = capacity
        self.spans: OrderedDict[str, ReadSpan] = OrderedDict()

    def record(self, evidence_id, result):
        receipt = result.get("read_receipt")
        if not isinstance(receipt, dict):
            return
        self.spans[evidence_id] = ReadSpan(
            evidence_id,
            result["path"],
            receipt["digest"],
            receipt["start_line"],
            receipt["end_line"],
        )
        self.spans.move_to_end(evidence_id)
        while len(self.spans) > self.capacity:
            self.spans.popitem(last=False)

    def available(self, request, contents):
        texts = []
        for item in request.get("input", []):
            if isinstance(item, dict) and item.get("type") in {
                "function_call_output",
                "custom_tool_call_output",
            }:
                texts.extend(output_texts(item.get("output")))
        available, evidence = {}, set()
        for span in self.spans.values():
            raw = contents.get(span.path)
            if raw is None or "sha256:" + hashlib.sha256(raw).hexdigest() != span.digest:
                continue
            args = {"path": span.path}
            if span.end_line:
                args.update(start_line=span.start_line, end_line=span.end_line)
            expected = source_read(raw, args)["content"]
            # Exact text leaf or a complete multiline output block. No partial
            # substring is promoted to proof of an entire requested span.
            if not expected or not any(
                text == expected
                or (
                    ("\n" + expected + ("" if expected.endswith("\n") else "\n"))
                    in ("\n" + text + ("" if text.endswith("\n") else "\n"))
                )
                for text in texts
            ):
                continue
            value = available.setdefault(
                span.path,
                {
                    "path": span.path,
                    "digest": span.digest,
                    "total_lines": len(raw.decode("utf-8").splitlines()),
                    "ranges": [],
                },
            )
            value["ranges"].append((span.start_line, span.end_line))
            evidence.add(span.evidence_id)
        for value in available.values():
            value["ranges"] = merge_ranges(value["ranges"])
        return available, evidence


def covers(available, path, start, end):
    return any(
        left <= start and right >= end for left, right in available.get(path, {}).get("ranges", ())
    )
