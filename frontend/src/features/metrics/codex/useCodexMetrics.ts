"use client";

import { useEffect, useState } from "react";
import { initializeLocalWorkspace, localSessionEnded } from "../../local-workspace/localWorkspaceClient";
import { readCodexMetrics } from "./codexMetricsClient";
import type { CodexMetricsFeed } from "./codexMetricsModel";

export function useCodexMetrics(sessionId?: string) {
  const [data, setData] = useState<CodexMetricsFeed | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const ended = () => {
      controller.abort(); clearTimeout(timer); setData(null); setLoading(false);
      setError("Phiên local đã kết thúc. Mở lại Workspace để kết nối.");
    };
    window.addEventListener(localSessionEnded, ended);
    async function load() {
      try {
        if (!(await initializeLocalWorkspace())) throw new Error("Chưa mở được phiên local.");
        const next = await readCodexMetrics(controller.signal,sessionId);
        if (!controller.signal.aborted) {
          setData(next); setError(""); setLoading(false);
          timer = setTimeout(() => { void load(); }, 5000);
        }
      } catch (failure) {
        if (!controller.signal.aborted) {
          setData(null); setError((failure as Error).message); setLoading(false);
        }
      }
    }
    void load();
    return () => { controller.abort(); clearTimeout(timer); window.removeEventListener(localSessionEnded, ended); };
  }, [revision,sessionId]);
  return {data, error, loading, reload: () => setRevision(value => value + 1)};
}
