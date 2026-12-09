"use client";

import { useEffect, useImperativeHandle, useState, type Ref } from "react";
import { SourceEditor } from "../code-changes/SourceEditor";
import { RepositoryExplorer } from "./navigation/RepositoryExplorer";
import { sequenceProjectSnapshot, readSequenceFile, type SequenceProject } from "./sequenceProjectApi";
import { sourceText, type SnapshotFile } from "./repositoryApi";
import { codexBranchLabels, type CodexBranch } from "../codex-agent/codexComparisonModel";
import type { RepositoryWorkspaceHandle } from "./RepositoryWorkspace";

export type SequenceWorkspaceState = {
  projectId: string;
  sequenceId: string;
  branch: CodexBranch;
  version: string;
  focusPath?: string;
};

export function SequenceWorkspace({projectId, sequenceId, branch, version, focusPath, ref}: SequenceWorkspaceState & {
  ref?: Ref<RepositoryWorkspaceHandle>;
}) {
  const [source, setSource] = useState<SequenceProject | null>(null);
  const [path, setPath] = useState("");
  const [content, setContent] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [binary, setBinary] = useState(false);
  function openFile(file: SnapshotFile) {
    if (file.path === path) return;
    setContent(null);
    setBinary(false);
    setPath(file.path);
  }
  useImperativeHandle(ref, () => ({
    requestLeave: action => action(), openProposal: () => {}, openFile,
  }));
  useEffect(() => {
    const controller = new AbortController();
    void sequenceProjectSnapshot(projectId, sequenceId, branch, controller.signal).then(value => {
      if (!controller.signal.aborted) {
        setSource(value);
        setPath(current => focusPath && value.snapshot.files.some(file => file.path === focusPath)
          ? focusPath : value.snapshot.files.some(file => file.path === current)
            ? current : value.snapshot.files[0]?.path ?? "");
        setError("");
      }
    }).catch(failure => {
      if (!controller.signal.aborted) {
        setSource(null);
        setError(failure.message);
      }
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [projectId, sequenceId, branch, version, focusPath]);
  useEffect(() => {
    const file = source?.snapshot.files.find(file => file.path === path);
    if (!source || !file) return;
    const controller = new AbortController();
    void readSequenceFile(projectId, sequenceId, branch, source.snapshot.snapshot_id, file, controller.signal)
      .then(bytes => {
        if (!controller.signal.aborted) {
          const text = sourceText(bytes);
          setContent(text);
          setBinary(text === null);
          setError("");
        }
      }).catch(failure => {
        if (!controller.signal.aborted) {
          setContent(null);
          setError(failure.message);
        }
      });
    return () => controller.abort();
  }, [source, path, projectId, sequenceId, branch]);
  const active = source?.snapshot.files.find(file => file.path === path);
  const notice = loading ? "Đang tải workspace…" : !active ? "Workspace chưa có tệp."
    : binary ? "Tệp nhị phân không hiển thị trong editor." : "Đang đọc tệp…";
  return (
    <div className="repository-workspace sequence-workspace" data-branch={branch}>
      <div className="repository-workspace-toolbar">
        <strong>{codexBranchLabels[branch]}</strong>
        <span>File được lưu tự động trong workspace nhánh</span>
        {source && <details><summary>Vị trí</summary><code>{source.location}</code></details>}
      </div>
      {error && <p role="alert" className="repository-error">{error}</p>}
      <div className="repository-source repository-workspace-body">
        <RepositoryExplorer files={source?.snapshot.files ?? []}
          activeId={active?.file_id ?? null} onOpen={openFile} />
        <div className="repository-editor-area">
          {active && content !== null
            ? <SourceEditor key={branch + path} value={content} path={path}
                readOnly active label={`Source ${codexBranchLabels[branch]} · ${path}`} />
            : <p className="repository-notice">{notice}</p>}
        </div>
      </div>
    </div>
  );
}
