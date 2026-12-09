"use client";

import { Button } from "@/components/ui/Button";

export function QuotationConnection({
  busy,
  onRetry,
}: {
  busy: boolean;
  onRetry: () => Promise<void>;
}) {
  return (
    <div className="quotation-connection">
      <p role="status">
        {busy
          ? "Đang mở Báo giá…"
          : "Chưa mở được Báo giá. Kiểm tra dịch vụ local."}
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
