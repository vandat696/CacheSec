"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import type { SnapshotFile } from "./repositoryApi";

export function OpenFileDialog({
  open,
  files,
  onOpen,
  onClose,
}: {
  open: boolean;
  files: SnapshotFile[];
  onOpen: (file: SnapshotFile) => void;
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [query, setQuery] = useState("");
  useEffect(() => {
    if (!open || !dialog.current) return;
    const element = dialog.current,
      trigger = document.activeElement;
    setQuery("");
    element.showModal();
    return () => {
      element.close();
      if (trigger instanceof HTMLElement && trigger.isConnected)
        trigger.focus();
    };
  }, [open]);
  return (
    <dialog
      ref={dialog}
      className="nui nui-theme nui-dialog repository-picker"
      aria-labelledby="open-file-title"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      <h2 id="open-file-title">Mở tệp</h2>
      <input
        aria-label="Tìm tệp"
        placeholder="Tìm theo tên hoặc đường dẫn…"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      <div className="repository-picker-list">
        {files
          .filter((file) =>
            file.path.toLowerCase().includes(query.toLowerCase()),
          )
          .map((file) => (
            <button
              type="button"
              key={file.file_id}
              onClick={() => {
                onClose();
                onOpen(file);
              }}
            >
              {file.path}
            </button>
          ))}
      </div>
      <Button variant="secondary" onClick={onClose}>
        Hủy
      </Button>
    </dialog>
  );
}
