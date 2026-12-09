"use client";

import { useEffect, useState } from "react";
import { initializeLocalWorkspace, localSessionEnded } from "../local-workspace/localWorkspaceClient";
import type { CodexSession } from "../codex-agent/codexModel";
import { listCodexHistory, readCodexHistory } from "./codexHistoryClient";
import type { CodexHistoryPage } from "./codexHistoryModel";

export function useCodexHistory(project: string, mode: string, offset: number, selected: string) {
  const [page,setPage] = useState<CodexHistoryPage | null>(null);
  const [session,setSession] = useState<CodexSession | null>(null);
  const [error,setError] = useState("");
  const [loading,setLoading] = useState(true);
  const [revision,setRevision] = useState(0);
  const id = selected || page?.items[0]?.id || "";
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const clear = () => {controller.abort();clearTimeout(timer);setPage(null);setSession(null);setLoading(false);setError("Phiên local đã kết thúc.");};
    window.addEventListener(localSessionEnded,clear);
    async function load() {
      try {
        if (!(await initializeLocalWorkspace())) throw new Error("Chưa kết nối được local.");
        const value = await listCodexHistory({offset,...(project ? {project} : {}),...(mode ? {mode} : {})},controller.signal);
        if (!controller.signal.aborted) {setPage(value);setError("");setLoading(false);timer=setTimeout(() => {void load();},5000);}
      } catch (failure) {
        if (!controller.signal.aborted) {setPage(null);setSession(null);setError((failure as Error).message);setLoading(false);}
      }
    }
    void load();
    return () => {controller.abort();clearTimeout(timer);window.removeEventListener(localSessionEnded,clear);};
  },[project,mode,offset,revision]);
  useEffect(() => {
    if (!id || !page) return;
    const controller = new AbortController();
    void readCodexHistory(id,controller.signal).then(value => {
      if (!controller.signal.aborted) {setSession(value);setError("");}
    }).catch(failure => {
      if (!controller.signal.aborted) {
        setSession(null);setError(failure.message);
        if ([401,403].includes(failure.status)) setPage(null);
      }
    });
    return () => controller.abort();
  },[id,page,revision]);
  return {page,session:session?.id === id ? session : null,id,error,loading,
    reload:() => {setLoading(true);setSession(null);setPage(null);setRevision(value => value+1);}};
}
