"use client";

import { useEffect, useRef } from "react";
import { Button } from "@/components/ui/Button";
import { ProjectFolderList } from "./ProjectFolderList";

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
  useEffect(() => {
    if (!open || !dialog.current) return;
    const element = dialog.current,
      trigger = document.activeElement;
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
      aria-labelledby="open-folder-title"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      <h2 id="open-folder-title">Mở folder/repo</h2>
      {open && (
        <ProjectFolderList onOpen={(id) => {
          onClose();
          onOpen(id);
        }} />
      )}
      <Button variant="secondary" onClick={onClose}>
        Hủy
      </Button>
    </dialog>
  );
}
