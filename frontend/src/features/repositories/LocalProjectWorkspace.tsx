"use client";

import {
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
  type Ref,
  type CSSProperties,
} from "react";
import { Button } from "@/components/ui/Button";
import { PaneResizeHandle } from "@/components/layout/PaneResizeHandle";
import { useRouter } from "next/navigation";
import { SourceEditor } from "../code-changes/SourceEditor";
import { UnsavedChangesDialog } from "../code-changes/UnsavedChangesDialog";
import { RepositoryExplorer } from "./navigation/RepositoryExplorer";
import { EditorTabs } from "./navigation/EditorTabs";
import { NewFileDialog } from "./NewFileDialog";
import type { RepositoryWorkspaceHandle } from "./RepositoryWorkspace";
import type { SnapshotFile } from "./repositoryApi";
import type { useRepository } from "./useRepository";
import type { LocalFileChange } from "./localProjectChange";

export function LocalProjectWorkspace({
  repo,
  ref,
}: {
  repo: ReturnType<typeof useRepository>;
  ref?: Ref<RepositoryWorkspaceHandle>;
}) {
  const [tabs, setTabs] = useState<string[]>(
    repo.selected ? [repo.selected.path] : [],
  );
  const [active, setActive] = useState(repo.selected?.path ?? "");
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const currentDrafts = useRef(drafts);
  const [newFile, setNewFile] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [explorerWidth, setExplorerWidth] = useState(240);
  const router = useRouter();
  const [pending, setPending] = useState<{
    action: () => void;
    paths: string[];
  } | null>(null);
  const attempts = useRef(
    new Map<string, { fingerprint: string; key: string }>(),
  );
  const snapshot = repo.snapshot!;
  const files = [
    ...snapshot.files,
    ...Object.keys(drafts)
      .filter((path) => !snapshot.files.some((f) => f.path === path))
      .map((path) => ({
        file_id: "draft:" + path,
        path,
        byte_size: 0,
        digest: "",
      })),
  ];
  const fileFor = (path: string) => files.find((file) => file.path === path);
  const contentFor = (path: string) => {
    const file = snapshot.files.find((file) => file.path === path);
    return file ? repo.openedFiles[file.file_id] : undefined;
  };
  const dirty = Object.keys(drafts).filter(
    (path) =>
      !snapshot.files.some((file) => file.path === path) ||
      drafts[path] !== (contentFor(path)?.text ?? ""),
  );
  function updateDrafts(next: Record<string, string>) {
    currentDrafts.current = next;
    setDrafts(next);
  }
  function requestLeave(action: () => void, paths = dirty) {
    if (busy) return;
    if (paths.length) setPending({ action, paths });
    else action();
  }
  function openFile(file: SnapshotFile) {
    setTabs((previous) =>
      previous.includes(file.path) ? previous : [...previous, file.path],
    );
    setActive(file.path);
    const saved = snapshot.files.find((item) => item.path === file.path);
    if (saved) void repo.select(saved);
  }
  function createFile(path: string) {
    updateDrafts({ ...currentDrafts.current, [path]: "" });
    setTabs((previous) => [...previous, path]);
    setActive(path);
    setNotice("");
  }
  function openChanges(changes: LocalFileChange[]) {
    requestLeave(() => {
      if (
        changes.some(
          (change) =>
            change.project_id !== repo.projectId ||
            change.base_manifest_digest !==
              repo.getLocalSnapshot()?.manifest_digest,
        )
      ) {
        setError(
          "Bản sửa không còn khớp source đang mở. Gửi lại yêu cầu từ source hiện tại.",
        );
        return;
      }
      updateDrafts({
        ...currentDrafts.current,
        ...Object.fromEntries(
          changes.map((change) => [change.path, change.content]),
        ),
      });
      setTabs((previous) => [
        ...new Set([...previous, ...changes.map((change) => change.path)]),
      ]);
      if (changes[0]) {
        setActive(changes[0].path);
        const saved = snapshot.files.find(
          (file) => file.path === changes[0].path,
        );
        if (saved) void repo.select(saved);
      }
      setNotice("Đã mở bản sửa · Ctrl+S để lưu");
      setError("");
    });
  }
  useImperativeHandle(ref, () => ({
    requestLeave,
    openProposal: () => {},
    openFile,
    newFile: () => setNewFile(true),
    openLocalChanges: openChanges,
  }));
  useEffect(() => {
    if (!dirty.length) return;
    const prevent = (event: BeforeUnloadEvent) => {
      event.preventDefault();
    };
    window.addEventListener("beforeunload", prevent);
    const navigate = (event: MouseEvent) => {
      if (
        event.defaultPrevented ||
        event.button ||
        event.ctrlKey ||
        event.metaKey ||
        event.shiftKey ||
        event.altKey
      )
        return;
      const link =
        event.target instanceof Element
          ? event.target.closest<HTMLAnchorElement>("a[href]")
          : null;
      if (!link || link.target || link.hasAttribute("download")) return;
      const url = new URL(link.href, location.href);
      if (
        url.origin !== location.origin ||
        url.pathname === location.pathname ||
        ["/workspace", "/metrics", "/history"].includes(url.pathname)
      )
        return;
      event.preventDefault();
      event.stopPropagation();
      setPending({
        action: () => router.push(url.pathname + url.search + url.hash),
        paths: dirty,
      });
    };
    document.addEventListener("click", navigate, true);
    return () => {
      window.removeEventListener("beforeunload", prevent);
      document.removeEventListener("click", navigate, true);
    };
  }, [dirty, router]);
  async function savePaths(paths: string[]) {
    if (busy) return false;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      for (const path of paths) {
        const text = currentDrafts.current[path];
        if (text === undefined) continue;
        const fingerprint = JSON.stringify([snapshot.snapshot_id, path, text]);
        let attempt = attempts.current.get(path);
        if (!attempt || attempt.fingerprint !== fingerprint) {
          attempt = { fingerprint, key: crypto.randomUUID() };
          attempts.current.set(path, attempt);
        }
        await repo.saveLocalFile(path, text, attempt.key);
        const next = { ...currentDrafts.current };
        delete next[path];
        updateDrafts(next);
        attempts.current.delete(path);
      }
      setNotice("Đã lưu vào project");
      return true;
    } catch (cause) {
      setError(
        (cause as Error).message || "Chưa lưu được. Bản đang sửa vẫn được giữ.",
      );
      return false;
    } finally {
      setBusy(false);
    }
  }
  function closeFile(file: SnapshotFile) {
    requestLeave(
      () => {
        const rest = tabs.filter((path) => path !== file.path);
        setTabs(rest);
        if (active === file.path) {
          setActive(rest.at(-1) ?? "");
          const next = snapshot.files.find((item) => item.path === rest.at(-1));
          if (next) void repo.select(next);
        }
      },
      dirty.includes(file.path) ? [file.path] : [],
    );
  }
  const activeFile = fileFor(active);
  const activeContent = contentFor(active);
  return (
    <div
      className="repository-workspace"
      data-explorer-open="true"
      style={{ "--explorer-width": `${explorerWidth}px` } as CSSProperties}
      onKeyDown={(event) => {
        if (
          (event.ctrlKey || event.metaKey) &&
          event.key.toLowerCase() === "s"
        ) {
          event.preventDefault();
          if (dirty.includes(active) && !busy) void savePaths([active]);
        }
      }}
    >
      <div className="repository-workspace-toolbar">
        <strong>{repo.projectId}</strong>
        <span className="repository-save-status" role="status">
          {dirty.length ? `${dirty.length} tệp chưa lưu` : notice}
        </span>
        <Button
          variant="tertiary"
          disabled={busy}
          onClick={() => setNewFile(true)}
        >
          Tệp mới
        </Button>
        <Button
          id="local-project-save"
          disabled={busy || !dirty.includes(active)}
          onClick={() => {
            void savePaths([active]);
          }}
        >
          Lưu <kbd>Ctrl S</kbd>
        </Button>
        <Button
          variant="secondary"
          disabled={busy || !dirty.length}
          onClick={() => {
            void savePaths(dirty);
          }}
        >
          Lưu tất cả
        </Button>
      </div>
      {error && error !== repo.error && (
        <p role="alert" className="repository-error">
          {error}
        </p>
      )}
      <div className="repository-source repository-workspace-body">
        <RepositoryExplorer
          files={files}
          activeId={activeFile?.file_id ?? null}
          dirtyPaths={dirty}
          onOpen={openFile}
        />
        <PaneResizeHandle
          label="Độ rộng Explorer"
          controls="repository-explorer"
          orientation="vertical"
          defaultSize={240}
          min={140}
          max={360}
          maxRatio={0.45}
          resizePane="before"
          onChange={setExplorerWidth}
        />
        <div className="repository-file repository-editor-column">
          <EditorTabs
            files={tabs
              .map(fileFor)
              .filter((file): file is SnapshotFile => !!file)}
            activeId={activeFile?.file_id ?? null}
            dirtyPaths={dirty}
            onSelect={openFile}
            onClose={closeFile}
          />
          <div
            className="repository-editor-area"
            id="repository-editor-panel"
            role="tabpanel"
          >
            {tabs.map((path) => {
              const file = fileFor(path),
                content = contentFor(path);
              if (
                !file ||
                content?.binary ||
                (drafts[path] === undefined && !content)
              )
                return null;
              return (
                <SourceEditor
                  key={path}
                  path={path}
                  value={drafts[path] ?? content?.text ?? ""}
                  readOnly={busy}
                  active={path === active}
                  label={`Nội dung ${path.split("/").at(-1)}`}
                  onChange={(text) =>
                    updateDrafts({ ...currentDrafts.current, [path]: text })
                  }
                  onSave={() => {
                    if (!busy && dirty.includes(path)) void savePaths([path]);
                  }}
                />
              );
            })}
            {!activeFile && (
              <p className="repository-editor-empty">
                Chọn tệp hoặc tạo tệp mới.
              </p>
            )}
            {activeContent?.binary && (
              <p className="repository-notice">
                Tệp nhị phân hoặc không phải UTF-8.
              </p>
            )}
            {repo.busy && <p role="status">Đang mở tệp…</p>}
          </div>
        </div>
      </div>
      <NewFileDialog
        open={newFile}
        existing={files.map((file) => file.path)}
        onCreate={createFile}
        onClose={() => setNewFile(false)}
      />
      <UnsavedChangesDialog
        open={!!pending}
        description="Các tệp đang sửa có thay đổi chưa lưu."
        onCancel={() => setPending(null)}
        onDiscard={() => {
          const next = { ...currentDrafts.current };
          for (const path of pending?.paths ?? []) delete next[path];
          updateDrafts(next);
          pending?.action();
          setPending(null);
        }}
        onSave={async () => {
          const ok = await savePaths(pending?.paths ?? []);
          if (ok) {
            pending?.action();
            setPending(null);
          }
          return ok;
        }}
      />
    </div>
  );
}
