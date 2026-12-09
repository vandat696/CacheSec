type TraceEvent = {
  event:
    "requested" | "completed" | "failed_or_unknown" | "unpaired" | "other_item";
  call?: number;
  tool?: string;
  target?: string;
  shadow?: string;
  agreed?: boolean;
};

export type CodexTrace = {
  status: "completed" | "incomplete" | "failed";
  cli_version: string;
  run_id: string;
  usage: { input?: number; output?: number };
  events: TraceEvent[];
};

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function event(value: unknown): value is TraceEvent {
  if (
    !record(value) ||
    typeof value.event !== "string" ||
    ![
      "requested",
      "completed",
      "failed_or_unknown",
      "unpaired",
      "other_item",
    ].includes(value.event)
  )
    return false;
  if (value.event === "other_item") return true;
  if (
    typeof value.tool !== "string" ||
    !["search_definition", "read_file", "other"].includes(value.tool)
  )
    return false;
  if (value.event !== "unpaired" || value.call !== undefined) {
    if (
      typeof value.call !== "number" ||
      !Number.isSafeInteger(value.call) ||
      value.call <= 0
    )
      return false;
  }
  const files = ["quotation_model.py", "quotation_validation.py"];
  return (
    (value.target === undefined ||
      (typeof value.target === "string" && files.includes(value.target))) &&
    (value.shadow === undefined ||
      (typeof value.shadow === "string" &&
        [...files, "abstain"].includes(value.shadow))) &&
    (value.agreed === undefined || typeof value.agreed === "boolean")
  );
}

export function parseCodexTrace(raw: string): CodexTrace {
  const value: unknown = JSON.parse(raw);
  if (
    !record(value) ||
    value.schema !== "cachesec.codex-observation.v1" ||
    value.mode !== "shadow" ||
    value.inference_bypassed !== 0 ||
    value.model_requests !== null ||
    typeof value.status !== "string" ||
    !["completed", "incomplete", "failed"].includes(value.status) ||
    typeof value.run_id !== "string" ||
    !/^[0-9a-f-]{36}$/i.test(value.run_id) ||
    value.cli_version !== "codex-cli 0.164.0" ||
    !Array.isArray(value.events) ||
    !value.events.every(event)
  ) {
    throw new Error("INVALID_CODEX_TRACE");
  }
  const usage = record(value.usage) ? value.usage : {};
  const tokens = (count: unknown) =>
    typeof count === "number" && Number.isSafeInteger(count) && count >= 0
      ? count
      : undefined;
  return {
    status: value.status as CodexTrace["status"],
    cli_version: value.cli_version,
    run_id: value.run_id,
    events: value.events,
    usage: {
      input: tokens(usage.input_tokens),
      output: tokens(usage.output_tokens),
    },
  };
}
