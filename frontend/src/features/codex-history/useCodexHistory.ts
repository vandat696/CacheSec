"use client";

import { useEffect, useRef, useState } from "react";
import { localSessionEnded } from "../local-workspace/localWorkspaceClient";
import type { CodexSession } from "../codex-agent/codexModel";
import { listCodexHistory, readCodexHistory } from "./codexHistoryClient";
import type { CodexHistoryItem } from "./codexHistoryModel";

/** Browsing the archive never closes or resumes the live Agent. */
export function useCodexHistory(connected: boolean, projectId?: string) {
  const [items,setItems] = useState<CodexHistoryItem[]>([]);
  const [total,setTotal] = useState(0);
  const [session,setSession] = useState<CodexSession | null>(null);
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(false);
  const [revision,setRevision] = useState(0);
  const alive = useRef(false);
  const pending = useRef<AbortController | null>(null);
  const loading = useRef(false);
  useEffect(() => {
    alive.current=true;
    const clear = () => {pending.current?.abort();setItems([]);setSession(null);setTotal(0);setError("Phiên local đã kết thúc.");};
    window.addEventListener(localSessionEnded,clear);
    return () => {alive.current=false;pending.current?.abort();window.removeEventListener(localSessionEnded,clear);};
  },[]);
  useEffect(() => {
    if (!connected) return;
    const controller = new AbortController();
    const clear = () => controller.abort();
    window.addEventListener(localSessionEnded,clear);
    void listCodexHistory(projectId ? {project:projectId} : {},controller.signal).then(page => {
      if (!controller.signal.aborted) {setItems(page.items);setTotal(page.total);setError("");}
    }).catch(failure => {
      if (!controller.signal.aborted) {setItems([]);setTotal(0);setSession(null);setError(failure.message);}
    });
    return () => {controller.abort();window.removeEventListener(localSessionEnded,clear);};
  },[connected,projectId,revision]);
  const archivedId=session?.id;
  useEffect(() => {
    if (!connected || !archivedId) return;
    const controller=new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const clear=() => {controller.abort();clearTimeout(timer);};
    window.addEventListener(localSessionEnded,clear);
    async function refresh() {
      try {
        const value=await readCodexHistory(archivedId!,controller.signal);
        if (value.projectId !== projectId) throw new Error("Phiên không thuộc repo đang mở.");
        if (!controller.signal.aborted) {setSession(value);timer=setTimeout(() => {void refresh();},5000);}
      } catch (failure) {
        if (!controller.signal.aborted) {
          setSession(null);setError((failure as Error).message);
          if ([401,403].includes((failure as {status?:number}).status ?? 0)) {setItems([]);setTotal(0);}
        }
      }
    }
    timer=setTimeout(() => {void refresh();},5000);
    return () => {clear();window.removeEventListener(localSessionEnded,clear);};
  },[archivedId,connected,projectId]);
  async function perform(action: (signal: AbortSignal) => Promise<void>) {
    if (!connected || loading.current) return;
    loading.current=true;setBusy(true);setError("");
    const controller=new AbortController();pending.current=controller;
    try {await action(controller.signal);}
    catch (failure) {
      if (alive.current && !controller.signal.aborted) {
        setSession(null);setError((failure as Error).message);
        if ([401,403].includes((failure as {status?:number}).status ?? 0)) {setItems([]);setTotal(0);}
      }
    } finally {loading.current=false;if(alive.current)setBusy(false);}
  }
  return {items,total,session,error,busy,
    reload:() => setRevision(value => value+1),
    back:() => {pending.current?.abort();setSession(null);setError("");},
    open:(id: string) => perform(async signal => {
      const value=await readCodexHistory(id,signal);
      if (value.projectId !== projectId) throw new Error("Phiên không thuộc repo đang mở.");
      if (alive.current && !signal.aborted) setSession(value);
    }),
    more:() => perform(async signal => {
      const page=await listCodexHistory({offset:items.length,...(projectId ? {project:projectId} : {})},signal);
      if (alive.current && !signal.aborted) {setItems(current=>[...new Map([...current,...page.items].map(item=>[item.id,item])).values()]);setTotal(page.total);}
    }),
  };
}
