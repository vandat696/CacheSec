"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { createProjectFolder, validNewProjectName, type ProjectFolder } from "./localProjectApi";
import { RepositoryApiError } from "./repositoryApi";

export function CreateProjectForm({ onCreated, onCancel }: {
  onCreated: (folder: ProjectFolder) => void;
  onCancel: () => void;
}) {
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const mounted = useRef(true);
  const sending = useRef(false);
  const attempt = useRef<{name: string; key: string} | null>(null);
  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; };
  }, []);
  return (
    <form className="repository-create-form" aria-label="Tạo repo" aria-busy={busy}
      onSubmit={(event) => {
        event.preventDefault();
        if (sending.current) return;
        const projectId = name.trim();
        if (!validNewProjectName(projectId)) {
          setError("Tên repo tối đa 80 ký tự: chữ không dấu, số, dấu gạch, gạch dưới hoặc chấm; ví dụ todo-api.");
          return;
        }
        if (attempt.current?.name !== projectId) attempt.current = {name: projectId, key: crypto.randomUUID()};
        sending.current = true;
        setBusy(true);
        setError("");
        void createProjectFolder(projectId, attempt.current.key).then((folder) => {
          if (mounted.current) onCreated(folder);
        }).catch((failure) => {
          if (mounted.current) setError(failure instanceof RepositoryApiError ? failure.message : "Không xác nhận được kết quả tạo repo. Tải lại danh sách.");
        }).finally(() => {
          sending.current = false;
          if (mounted.current) setBusy(false);
        });
      }}>
      <input aria-label="Tên repo mới" placeholder="todo-api" value={name} maxLength={80}
        autoFocus required disabled={busy} onChange={(event) => { setName(event.target.value); setError(""); }} />
      <p>Tạo folder trống trong thư mục repo.</p>
      {error && <p role="alert">{error}</p>}
      <div className="nui-row">
        <Button type="button" variant="secondary" disabled={busy} onClick={onCancel}>Hủy</Button>
        <Button type="submit" loading={busy} loadingLabel="Đang tạo…" disabled={!name.trim()}>Tạo và mở</Button>
      </div>
    </form>
  );
}
