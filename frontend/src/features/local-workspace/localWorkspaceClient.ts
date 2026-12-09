import { clearBrowserContextCache } from "../context-cache/dexieContextCache.ts";

const endpoint = "/api/local-control/session";
export const localSessionEnded = "cachesec-local-session-ended";
let bootstrap: Promise<boolean> | null = null;

async function request(
  method: string,
  body?: { launch: string } | { action: "connect" },
) {
  const response = await fetch(endpoint, {
    method,
    credentials: "same-origin",
    cache: "no-store",
    redirect: "error",
    headers: {
      "X-CacheSec-Workspace": "1",
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok)
    throw new Error("Chưa mở được phiên local. Kiểm tra dịch vụ rồi thử lại.");
  const value: unknown = await response.json();
  return (
    !!value &&
    typeof value === "object" &&
    "connected" in value &&
    value.connected === true
  );
}

export function initializeLocalWorkspace() {
  if (bootstrap) return bootstrap;
  let opening: Promise<boolean>;
  if (location.hash.startsWith("#local-launch=")) {
    const launch = location.hash.slice("#local-launch=".length);
    // Erase the one-use capability before any network operation; never browser storage.
    history.replaceState(
      history.state,
      "",
      location.pathname + location.search,
    );
    opening = /^[a-f0-9]{64}$/.test(launch)
      ? request("POST", { launch })
      : Promise.reject(new Error("Liên kết mở project không hợp lệ."));
  } else {
    opening = request("GET").then(
      (connected) => connected || request("POST", { action: "connect" }),
    );
  }
  // Share in-flight initialization across mounted views and StrictMode replay, including failures.
  const pending = opening.finally(() => {
    if (bootstrap === pending) bootstrap = null;
  });
  bootstrap = pending;
  return pending;
}
export function clearLocalBootstrap() {
  bootstrap = null;
}
export async function closeLocalWorkspace() {
  clearLocalBootstrap();
  window.dispatchEvent(new Event(localSessionEnded));
  // Closing the server session must still be attempted if browser storage fails.
  const results = await Promise.allSettled([
    clearBrowserContextCache(),
    request("DELETE"),
  ]);
  for (const result of results)
    if (result.status === "rejected") throw result.reason;
}
