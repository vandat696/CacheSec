"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { listProjectFolders, type ProjectFolder } from "./localProjectApi";
import { CreateProjectForm } from "./CreateProjectForm";

export function ProjectFolderList({ onOpen }: { onOpen: (id: string) => void }) {
  const [folders, setFolders] = useState<ProjectFolder[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [creating, setCreating] = useState(false);
  function reload() {
    setLoading(true);
    setError(false);
    setFolders([]);
    setAttempt((value) => value + 1);
  }
  useEffect(() => {
    const controller = new AbortController();
    listProjectFolders(controller.signal)
      .then((value) => {
        if (!controller.signal.aborted) setFolders(value);
      })
      .catch(() => {
        if (!controller.signal.aborted) setError(true);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [attempt]);
  const matches = folders.filter((folder) =>
    folder.name.toLocaleLowerCase().includes(query.toLocaleLowerCase()),
  );
  return (
    <div className="repository-folder-list">
      <div className="repository-picker-actions">
        <Button variant="secondary" data-action="create-project" onClick={() => setCreating(true)}>Tạo repo</Button>
        <Button variant="tertiary" data-action="reload-projects" disabled={loading} onClick={reload}>Tải lại</Button>
      </div>
      {creating && <CreateProjectForm onCancel={() => setCreating(false)} onCreated={(folder) => {
        setCreating(false);
        setQuery("");
        setFolders((current) => [...current.filter((item) => item.id !== folder.id), folder]);
        onOpen(folder.id);
      }} />}
      <input
        aria-label="Tìm repo"
        placeholder="Tìm repo…"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      {loading ? (
        <p role="status">Đang tải repo…</p>
      ) : error ? (
        <>
          <p role="alert">
            Không tải được danh sách repo. Kiểm tra dịch vụ hoặc tải lại Workspace.
          </p>
          <Button
            variant="secondary"
            data-action="retry-projects"
            onClick={reload}
          >
            Thử lại
          </Button>
        </>
      ) : (
        <div className="repository-picker-list">
          {matches.map((folder) => (
            <button type="button" key={folder.id} onClick={() => onOpen(folder.id)}>
              {folder.name}
            </button>
          ))}
          {!folders.length && <p>Chưa có repo.</p>}
          {!!folders.length && !matches.length && <p>Không tìm thấy repo.</p>}
        </div>
      )}
    </div>
  );
}
