"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { listProjectFolders, type ProjectFolder } from "./localProjectApi";

export function ProjectFolderList({ onOpen }: { onOpen: (id: string) => void }) {
  const [folders, setFolders] = useState<ProjectFolder[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);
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
            onClick={() => {
              setLoading(true);
              setError(false);
              setFolders([]);
              setAttempt((value) => value + 1);
            }}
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
