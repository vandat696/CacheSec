"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";

export function NewFileDialog({
  open,
  existing,
  onCreate,
  onClose,
}: {
  open: boolean;
  existing: string[];
  onCreate: (path: string) => void;
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [path, setPath] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    if (!open || !dialog.current) return;
    const element = dialog.current,
      trigger = document.activeElement;
    setPath("");
    setError("");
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
      className="nui nui-theme nui-dialog"
      aria-labelledby="new-file-title"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (
            !path ||
            path.length > 1024 ||
            path
              .split("/")
              .some((part) => !/^[A-Za-z0-9_][A-Za-z0-9_.-]*$/.test(part)) ||
            existing.some((item) => item.toLowerCase() === path.toLowerCase())
          ) {
            setError("Đường dẫn không hợp lệ hoặc tệp đã tồn tại.");
            return;
          }
          onCreate(path);
          onClose();
        }}
      >
        <h2 id="new-file-title">Tệp mới</h2>
        <input
          aria-label="Đường dẫn tệp mới"
          placeholder="src/example.py"
          value={path}
          required
          onChange={(event) => setPath(event.target.value)}
        />
        {error && <p role="alert">{error}</p>}
        <div className="nui-row">
          <Button variant="secondary" onClick={onClose}>
            Hủy
          </Button>
          <Button type="submit">Tạo</Button>
        </div>
      </form>
    </dialog>
  );
}
