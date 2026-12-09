"use client";

import { useEffect, useRef, useState } from "react";
import {
  codexErrors,
  type CodexCacheMode,
  type CodexSession,
} from "./codexModel";

type History = { id: string; createdAt: number; snapshotId: string };
async function request(body: object, signal?: AbortSignal) {
  const response = await fetch("/api/local-control/codex-agent", {
    method: "POST",
    credentials: "same-origin",
    cache: "no-store",
    redirect: "error",
    signal,
    headers: {
      "Content-Type": "application/json",
      "X-CacheSec-Workspace": "1",
    },
    body: JSON.stringify(body),
  });
  const value = await response.json();
  if (!response.ok)
    throw new Error(
      codexErrors[value.error] ??
        "Không hoàn tất thao tác Codex. Kiểm tra phiên local và tiến trình.",
    );
  return value;
}

export function useCodexAgent(
  snapshotId: string | undefined,
  connected: boolean,
  projectId?: string,
) {
  const [session, setSession] = useState<CodexSession | null>(null);
  const [history, setHistory] = useState<History[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const alive = useRef(true);
  const sending = useRef(false);
  const attempt = useRef<{ prompt: string; key: string } | null>(null);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);
  useEffect(() => {
    if (!connected) return;
    const controller = new AbortController();
    request({ action: "list" }, controller.signal)
      .then((items: History[]) => {
        setHistory(items.filter((item) => item.snapshotId === snapshotId));
        const latest = items.find((item) => item.snapshotId === snapshotId);
        if (latest)
          return request(
            { action: "read", id: latest.id },
            controller.signal,
          ).then(setSession);
      })
      .catch((value) => {
        if (!controller.signal.aborted) setError(String(value.message));
      });
    return () => controller.abort();
  }, [connected, snapshotId]);
  const id = session?.id;
  useEffect(() => {
    if (!id) return;
    return () => {
      void request({ action: "close", id }).catch(() => {});
    };
  }, [id]);
  const active =
    !!session && ["starting", "ready", "running"].includes(session.status);
  useEffect(() => {
    if (!id || !active || !connected) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const value = await request({ action: "read", id }, controller.signal);
        if (!controller.signal.aborted) {
          setSession(value);
          timer = setTimeout(() => {
            void poll();
          }, 650);
        }
      } catch (value) {
        if (!controller.signal.aborted) {
          setError((value as Error).message);
          setSession(null);
        }
      }
    }
    void poll();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [id, active, connected]);

  async function perform(action: () => Promise<void>) {
    if (sending.current) return;
    sending.current = true;
    setBusy(true);
    setError("");
    try {
      await action();
      return true;
    } catch (value) {
      if (alive.current) setError((value as Error).message);
      return false;
    } finally {
      sending.current = false;
      if (alive.current) setBusy(false);
    }
  }
  const create = (cacheMode: CodexCacheMode = "off") =>
    perform(async () => {
      if (!snapshotId) return;
      if (session && active) await request({ action: "close", id: session.id });
      const value = await request({
        action: "start",
        id: crypto.randomUUID(),
        snapshotId,
        cacheMode,
        projectId,
      });
      if (alive.current) {
        setSession(value);
        const items: History[] = await request({ action: "list" });
        setHistory(items.filter((item) => item.snapshotId === snapshotId));
      }
    });
  const send = (prompt: string) =>
    perform(async () => {
      if (!session || !prompt.trim()) return;
      if (attempt.current?.prompt !== prompt)
        attempt.current = { prompt, key: crypto.randomUUID() };
      const value = await request({
        action: "send",
        id: session.id,
        prompt,
        key: attempt.current.key,
      });
      attempt.current = null;
      if (alive.current) setSession(value);
    });
  const stop = () =>
    perform(async () => {
      if (session)
        setSession(await request({ action: "stop", id: session.id }));
    });
  const open = (identifier: string) =>
    perform(async () => {
      if (session && active && session.id !== identifier)
        await request({ action: "close", id: session.id });
      setSession(await request({ action: "read", id: identifier }));
    });
  return { session, history, error, busy, create, send, stop, open };
}
