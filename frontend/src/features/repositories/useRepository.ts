"use client";

import { useEffect, useEffectEvent, useRef, useState } from "react";
import {
  clearLocalBootstrap,
  closeLocalWorkspace,
  initializeLocalWorkspace,
  localSessionEnded,
} from "../local-workspace/localWorkspaceClient";
import {
  ChangeApiError,
  ChangeWorkflowClient,
  editablePath,
  type Revision,
} from "../code-changes/changeWorkflowApi";
import {
  readViewReference,
  writeViewReference,
} from "../workbench/viewReferences";
import { AgentHttpClient } from "../agent/agentApi";
import { clearBrowserContextCache } from "../context-cache/dexieContextCache";
import { LocalProjectHttpClient, saveProjectFile } from "./localProjectApi";
import {
  RepositoryApiError,
  RepositoryHttpClient,
  sourceText,
  type Repository,
  type RepositorySnapshot,
  type SnapshotFile,
} from "./repositoryApi";

export type RepositoryFileContent = {
  text: string | null;
  raw: string | null;
  binary: boolean;
};

function decodeFile(bytes: Uint8Array): RepositoryFileContent {
  const text = sourceText(bytes);
  return {
    text,
    binary: text === null,
    raw:
      text === null
        ? null
        : new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(
            bytes,
          ),
  };
}

export function useRepository() {
  const [repository, setRepository] = useState<Repository | null>(null);
  const [sessionReady, setSessionReady] = useState(false);
  const [projectId, setProjectId] = useState<string>();
  const [snapshot, setSnapshot] = useState<RepositorySnapshot | null>(null);
  const [contextSnapshot, setContextSnapshot] =
    useState<RepositorySnapshot | null>(null);
  const [selected, setSelected] = useState<SnapshotFile | null>(null);
  const [content, setContent] = useState<string | null>(null);
  const [binary, setBinary] = useState(false);
  const [rawContent, setRawContent] = useState<string | null>(null);
  const [changes, setChanges] = useState<ChangeWorkflowClient | null>(null);
  const [agent, setAgent] = useState<AgentHttpClient | null>(null);
  const [restoredRevision, setRestoredRevision] = useState<Revision | null>(
    null,
  );
  const [openedFiles, setOpenedFiles] = useState<
    Record<string, RepositoryFileContent>
  >({});
  const [busy, setBusy] = useState(false);
  const [checkingSession, setCheckingSession] = useState(true);
  const [error, setError] = useState("");
  const [requestId, setRequestId] = useState<string>();
  const client = useRef<Pick<
    RepositoryHttpClient,
    "describe" | "capture" | "get" | "readFile"
  > | null>(null);
  const current = useRef<AbortController | null>(null);
  const localSession = useRef(false);
  const localSnapshot = useRef<RepositorySnapshot | null>(null);
  const fileContents = useRef<Record<string, RepositoryFileContent>>({});
  function rememberFiles(contents: Record<string, RepositoryFileContent>) {
    fileContents.current = contents;
    setOpenedFiles(contents);
  }
  useEffect(
    () => () => {
      current.current?.abort();
      client.current = null;
    },
    [],
  );
  const endSession = useEffectEvent(() => {
    if (localSession.current) {
      localSession.current = false;
      clearConnection();
    }
  });
  useEffect(() => {
    const ended = () => endSession();
    window.addEventListener(localSessionEnded, ended);
    return () => window.removeEventListener(localSessionEnded, ended);
  }, []);

  async function acceptSession() {
    localSession.current = true;
    setSessionReady(true);
    if (readViewReference("proposal") || readViewReference("comparison"))
      await connect();
  }
  const openSession = useEffectEvent(acceptSession);
  useEffect(() => {
    let cancelled = false;
    initializeLocalWorkspace()
      .then(async (connected) => {
        if (!cancelled && connected) await openSession();
      })
      .catch(() => {
        if (!cancelled)
          setError("Chưa mở được phiên local. Kiểm tra dịch vụ rồi thử lại.");
      })
      .finally(() => {
        if (!cancelled) {
          clearLocalBootstrap();
          setCheckingSession(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  function clearFile() {
    setSelected(null);
    setContent(null);
    setRawContent(null);
    setBinary(false);
  }
  function clearSource() {
    localSnapshot.current = null;
    setSnapshot(null);
    setContextSnapshot(null);
    rememberFiles({});
    setRestoredRevision(null);
    clearFile();
  }
  function clearConnection() {
    setSessionReady(false);
    localSnapshot.current = null;
    current.current?.abort();
    current.current = null;
    client.current = null;
    setChanges(null);
    setAgent(null);
    setRepository(null);
    setProjectId(undefined);
    clearSource();
    setError("");
    setRequestId(undefined);
    setBusy(false);
    void clearBrowserContextCache().catch(() =>
      setError(
        "Chưa xóa được cache trình duyệt. Hãy xóa dữ liệu trang trước khi đổi tài khoản.",
      ),
    );
  }
  function disconnect() {
    clearConnection();
    if (localSession.current) {
      localSession.current = false;
      void closeLocalWorkspace().catch(() =>
        setError(
          "Chưa đóng được phiên local. Hãy đóng trình duyệt và thử lại.",
        ),
      );
    }
  }
  function begin() {
    current.current?.abort();
    const controller = new AbortController();
    current.current = controller;
    setBusy(true);
    setError("");
    setRequestId(undefined);
    return controller;
  }
  function active(controller: AbortController) {
    return current.current === controller && !controller.signal.aborted;
  }
  async function run(work: (signal: AbortSignal) => Promise<() => void>) {
    const controller = begin();
    try {
      const apply = await work(controller.signal);
      if (active(controller)) apply();
    } catch (failure) {
      if (!active(controller)) return;
      // No new source is accepted on failure. Keep local editor buffers on conflicts/outages.
      const denied =
        failure instanceof RepositoryApiError &&
        [401, 403, 404].includes(failure.status);
      if (!projectId || denied) clearSource();
      if (
        (failure instanceof RepositoryApiError ||
          failure instanceof ChangeApiError) &&
        [401, 403, 404].includes(failure.status)
      ) {
        client.current = null;
        setRepository(null);
        setChanges(null);
        setAgent(null);
        if ([401, 403].includes(failure.status)) setSessionReady(false);
      }
      setError(
        failure instanceof RepositoryApiError ||
          failure instanceof ChangeApiError
          ? failure.message
          : "Không kết nối được API control.",
      );
      setRequestId(
        failure instanceof RepositoryApiError ||
          failure instanceof ChangeApiError
          ? failure.requestId
          : undefined,
      );
    } finally {
      if (active(controller)) setBusy(false);
    }
  }
  async function retry() {
    setCheckingSession(true);
    setError("");
    try {
      if (await initializeLocalWorkspace()) await acceptSession();
    } catch {
      setError("Chưa mở được phiên local. Kiểm tra dịch vụ rồi thử lại.");
    } finally {
      setCheckingSession(false);
    }
  }
  async function connect() {
    localSnapshot.current = null;
    setProjectId(undefined);
    client.current = null;
    setRepository(null);
    clearSource();
    setChanges(null);
    setAgent(null);
    localSession.current = true;
    const baseUrl = "/api/local-control";
    const api = new RepositoryHttpClient(baseUrl, null);
    const workflow = new ChangeWorkflowClient(baseUrl, null);
    await run(async (signal) => {
      const data = await api.describe(signal);
      const proposalId = readViewReference("proposal");
      const revision = proposalId
        ? await workflow.open(proposalId, signal)
        : null;
      const opened = await prepareSnapshot(
        api,
        data.repository_identity,
        signal,
      );
      return () => {
        client.current = api;
        setRepository(data);
        setChanges(workflow);
        setAgent(new AgentHttpClient(baseUrl, null));
        setRestoredRevision(revision);
        opened();
      };
    });
  }
  async function prepareSnapshot(
    api: NonNullable<typeof client.current>,
    identity: string,
    signal: AbortSignal,
    snapshotId?: string,
  ) {
    const data = await (snapshotId
      ? api.get(snapshotId, signal)
      : api.capture(signal));
    if (data.repository_identity !== identity)
      throw new RepositoryApiError(502);
    const file = data.files.find((item) => item.path === editablePath);
    const bytes = file
      ? await api.readFile(data.snapshot_id, file, signal)
      : null;
    const content = bytes ? decodeFile(bytes) : null;
    return () => {
      setSnapshot(data);
      setContextSnapshot(data);
      if (api instanceof LocalProjectHttpClient) localSnapshot.current = data;
      if (file && content) {
        setSelected(file);
        setContent(content.text);
        setBinary(content.binary);
        setRawContent(content.raw);
        rememberFiles({ [file.file_id]: content });
      }
    };
  }
  async function load(snapshotId?: string) {
    const api = client.current,
      identity = repository?.repository_identity;
    if (!api || !identity) return;
    writeViewReference("proposal", null);
    clearSource();
    await run((signal) => prepareSnapshot(api, identity, signal, snapshotId));
  }
  async function openFolder(id: string) {
    writeViewReference("proposal", null);
    writeViewReference("comparison", null);
    client.current = null;
    setRepository(null);
    setProjectId(undefined);
    clearSource();
    setChanges(null);
    setAgent(null);
    await run(async (signal) => {
      const api = new LocalProjectHttpClient(id);
      const data = await api.capture(signal);
      const repository = await api.describe();
      const file = data.files[0];
      const bytes = file
        ? await api.readFile(data.snapshot_id, file, signal)
        : null;
      const content = bytes ? decodeFile(bytes) : null;
      return () => {
        localSnapshot.current = data;
        client.current = api;
        setRepository(repository);
        setSnapshot(data);
        setContextSnapshot(data);
        setProjectId(id);
        if (file && content) {
          setSelected(file);
          setContent(content.text);
          setRawContent(content.raw);
          setBinary(content.binary);
          rememberFiles({ [file.file_id]: content });
        }
      };
    });
  }
  async function select(file: SnapshotFile) {
    const api = client.current,
      saved = snapshot;
    if (!api || !saved || selected?.file_id === file.file_id) return;
    clearFile();
    await run(async (signal) => {
      const bytes = await api.readFile(saved.snapshot_id, file, signal);
      const content = decodeFile(bytes);
      return () => {
        setSelected(file);
        setContent(content.text);
        setBinary(content.binary);
        setRawContent(content.raw);
        rememberFiles({ ...fileContents.current, [file.file_id]: content });
      };
    });
  }
  async function sourceSaved(revision: Revision) {
    const api = client.current;
    if (!api) return;
    const data = await api.get(
      revision.candidate_snapshot_id,
      new AbortController().signal,
    );
    if (
      client.current === api &&
      data.repository_identity === repository?.repository_identity
    )
      setContextSnapshot(data);
  }
  async function saveLocalFile(path: string, text: string, key: string) {
    if (!projectId || !localSnapshot.current) throw new RepositoryApiError(404);
    const before = localSnapshot.current,
      api = client.current;
    const result = await saveProjectFile(
      projectId,
      before.snapshot_id,
      path,
      text,
      key,
    );
    const data = result.binding.snapshot;
    if (client.current !== api) throw new RepositoryApiError(409);
    localSnapshot.current = data;
    const opened: Record<string, RepositoryFileContent> = {};
    for (const file of data.files) {
      const old = before.files.find(
        (item) => item.path === file.path && item.digest === file.digest,
      );
      if (old && fileContents.current[old.file_id])
        opened[file.file_id] = fileContents.current[old.file_id];
      if (file.file_id === result.file.file_id) {
        const bytes = Uint8Array.from(atob(result.file.content), (char) =>
          char.charCodeAt(0),
        );
        opened[file.file_id] = decodeFile(bytes);
      }
    }
    setSnapshot(data);
    setContextSnapshot(data);
    rememberFiles({ ...fileContents.current, ...opened });
    const activeFile = data.files.find((file) => file.path === path);
    if (activeFile) {
      setSelected(activeFile);
      setContent(opened[activeFile.file_id]?.text ?? null);
      setRawContent(opened[activeFile.file_id]?.raw ?? null);
      setBinary(false);
    }
    return result;
  }
  return {
    repository,
    sessionReady,
    projectId,
    snapshot,
    contextSnapshot,
    selected,
    content,
    rawContent,
    changes,
    agent,
    restoredRevision,
    openedFiles,
    binary,
    busy: busy || checkingSession,
    error,
    requestId,
    connect,
    retry,
    disconnect,
    load,
    openFolder,
    select,
    sourceSaved,
    saveLocalFile,
    getLocalSnapshot: () => localSnapshot.current,
  };
}
