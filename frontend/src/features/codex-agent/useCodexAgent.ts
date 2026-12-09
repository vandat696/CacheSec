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
  const interaction = useRef(0);
  const submission = useRef<AbortController | null>(null);
  const attempt = useRef<{ sessionId: string; prompt: string; key: string } | null>(null);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      submission.current?.abort();
    };
  }, []);
  useEffect(() => {
    if (!connected) return;
    const controller = new AbortController();
    const version = interaction.current;
    request({ action: "list" }, controller.signal)
      .then((items: History[]) => {
        if (controller.signal.aborted || version !== interaction.current) return;
        setHistory(items.filter((item) => item.snapshotId === snapshotId));
        const latest = items.find((item) => item.snapshotId === snapshotId);
        if (latest)
          return request(
            { action: "read", id: latest.id },
            controller.signal,
          ).then((value) => {
            if (!controller.signal.aborted && version === interaction.current)
              setSession(value);
          });
      })
      .catch((value) => {
        if (!controller.signal.aborted && version === interaction.current)
          setError(String(value.message));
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
    if (!id || !active || !connected || busy) return;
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
  }, [id, active, connected, busy]);

  async function perform(action: () => Promise<void>) {
    if (sending.current) return;
    sending.current = true;
    interaction.current++;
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
  async function startSession(cacheMode: CodexCacheMode, signal?: AbortSignal): Promise<CodexSession> {
    if (!connected || !snapshotId || !alive.current || signal?.aborted)
      throw new Error("Chọn lại repo trước khi gửi yêu cầu.");
    if (session?.status === "running")
      throw new Error("Chờ lượt hiện tại kết thúc trước khi mở phiên mới.");
    if (session && active)
      await request({ action: "close", id: session.id }, signal);
    if (!alive.current || signal?.aborted)
      throw new Error("Đã dừng mở phiên Codex.");
    const value: CodexSession = await request({
      action: "start",
      id: crypto.randomUUID(),
      snapshotId,
      cacheMode,
      projectId,
    }, signal);
    if (alive.current && !signal?.aborted) {
      setSession(value);
      setHistory((items) => [{id: value.id, snapshotId: value.snapshotId, createdAt: value.createdAt}, ...items.filter((item) => item.id !== value.id)]);
    }
    return value;
  }
  const create = (cacheMode: CodexCacheMode = "off") =>
    perform(async () => { await startSession(cacheMode); });
  const send = (prompt: string, cacheMode: CodexCacheMode = "off") =>
    perform(async () => {
      if (!connected || !snapshotId || !prompt.trim())
        throw new Error("Chọn repo và nhập yêu cầu trước khi gửi.");
      if (session?.status === "running" &&
          (session.cacheMode === "compare" || (session.cacheMode ?? "off") !== cacheMode))
        throw new Error("Chờ lượt hiện tại kết thúc trước khi gửi.");
      const controller = new AbortController();
      submission.current = controller;
      const timeout = setTimeout(() => controller.abort(), 90_000);
      try {
        let target = session;
        if (!target || ["closed", "error"].includes(target.status) ||
            (target.cacheMode ?? "off") !== cacheMode)
          target = await startSession(cacheMode, controller.signal);
        while (target.status === "starting") {
          await new Promise((resolve) => setTimeout(resolve, 650));
          if (!alive.current || controller.signal.aborted)
            throw new Error("Đã dừng chờ Codex. Yêu cầu chưa được tự gửi lại.");
          target = await request({action: "read", id: target.id}, controller.signal) as CodexSession;
          if (alive.current && !controller.signal.aborted) setSession(target);
        }
        if (!alive.current || controller.signal.aborted)
          throw new Error("Đã dừng gửi yêu cầu Codex.");
        if (target.snapshotId !== snapshotId || target.projectId !== projectId ||
            (target.cacheMode ?? "off") !== cacheMode)
          throw new Error("Phiên Codex không khớp repo hoặc chế độ đã chọn.");
        if (!["ready", "running"].includes(target.status)) {
          const failure = target.events.findLast((event) => event.kind === "error");
          throw new Error(codexErrors[String(failure?.data.code)] ?? codexErrors.CODEX_START_FAILED);
        }
        if (target.status === "running" && cacheMode === "compare")
          throw new Error("Chờ cặp so sánh hiện tại kết thúc trước khi gửi.");
        if (attempt.current?.prompt !== prompt || attempt.current?.sessionId !== target.id)
          attempt.current = {sessionId: target.id, prompt, key: crypto.randomUUID()};
        const value = await request({
          action: "send",
          id: target.id,
          prompt,
          key: attempt.current.key,
        }, controller.signal);
        attempt.current = null;
        if (alive.current && !controller.signal.aborted) setSession(value);
      } finally {
        clearTimeout(timeout);
        if (submission.current === controller) submission.current = null;
      }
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
