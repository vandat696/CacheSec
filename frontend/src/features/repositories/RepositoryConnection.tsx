"use client";

import { Button } from "@/components/ui/Button";

export function RepositoryConnection({
  busy,
  onRetry,
}: {
  busy: boolean;
  onRetry: () => Promise<void>;
}) {
  return (
    <div className="repository-connection">
      <p role="status">
        {busy
          ? "Đang mở Workspace…"
          : "Chưa mở được Workspace. Kiểm tra dịch vụ local."}
      </p>
      {!busy && (
        <Button
          onClick={() => {
            void onRetry();
          }}
        >
          Thử lại
        </Button>
      )}
    </div>
  );
}
