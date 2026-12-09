"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { listProjectFolders, type ProjectFolder } from "./localProjectApi";

export function OpenFolderDialog({
  open,
  onOpen,
  onClose,
}: {
  open: boolean;
  onOpen: (id: string) => void;
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [folders, setFolders] = useState<ProjectFolder[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!open || !dialog.current) return;
    const element = dialog.current,
      trigger = document.activeElement;
    const controller = new AbortController();
    element.showModal();
    setLoading(true);
    setError("");
    setQuery("");
    listProjectFolders(controller.signal)
      .then((value) => {
        if (!controller.signal.aborted) setFolders(value);
      })
      .catch(() => {
        if (!controller.signal.aborted)
          setError(
            "Không mở được danh sách folder. Kiểm tra phiên local và thư mục project.",
          );
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => {
      controller.abort();
      element.close();
      if (trigger instanceof HTMLElement && trigger.isConnected)
        trigger.focus();
    };
  }, [open]);
  return (
    <dialog
      ref={dialog}
      className="nui nui-theme nui-dialog repository-picker"
      aria-labelledby="open-folder-title"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      <h2 id="open-folder-title">Mở folder/repo</h2>
      <input
        aria-label="Tìm folder"
        placeholder="Tìm folder…"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      {loading ? (
        <p role="status">Đang tải…</p>
      ) : error ? (
        <p role="alert">{error}</p>
      ) : (
        <div className="repository-picker-list">
          {folders
            .filter((folder) =>
              folder.name
                .toLocaleLowerCase()
                .includes(query.toLocaleLowerCase()),
            )
            .map((folder) => (
              <button
                type="button"
                key={folder.id}
                onClick={() => {
                  onClose();
                  onOpen(folder.id);
                }}
              >
                {folder.name}
              </button>
            ))}
          {!folders.length && <p>Chưa có folder project.</p>}
        </div>
      )}
      <Button variant="secondary" onClick={onClose}>
        Hủy
      </Button>
    </dialog>
  );
}
