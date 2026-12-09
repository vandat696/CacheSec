import { CodexFixtureError } from "./codexFixtureRunner.ts";

export async function handleCodexDemo(
  request: Request,
  enabled: boolean,
  authorize: (request: Request) => Promise<number>,
  run: (key: string) => Promise<string>,
) {
  const headers = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  };
  const failure = (status: number, code: string) =>
    Response.json({ code }, { status, headers });
  if (!enabled) return failure(403, "DEMO_DISABLED");
  const key = request.headers.get("idempotency-key") ?? "";
  if (
    request.body ||
    new URL(request.url).search ||
    !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(
      key,
    )
  )
    return failure(400, "INVALID_REQUEST");
  const before = await authorize(request);
  if (before !== 200) return failure(before, "DEMO_SESSION_UNAVAILABLE");
  try {
    const report = await run(key);
    const after = await authorize(request);
    if (after !== 200) return failure(after, "DEMO_SESSION_UNAVAILABLE");
    return new Response(report, {
      headers: { ...headers, "Content-Type": "application/json" },
    });
  } catch (error) {
    if (error instanceof CodexFixtureError)
      return failure(error.status, error.message);
    return failure(503, "DEMO_UNAVAILABLE");
  }
}
