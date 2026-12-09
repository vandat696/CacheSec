"use client";

import { Button } from "@/components/ui/Button";
import type { useComparison } from "./useComparison";

export function ComparisonOptions({
  comparison,
}: {
  comparison: ReturnType<typeof useComparison>;
}) {
  const { pair, busy, open } = comparison;
  function download() {
    if (!pair) return;
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(pair, null, 2)], { type: "application/json" }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = `cachesec-${pair.pair_id}.json`;
    link.click();
    URL.revokeObjectURL(url);
  }
  return (
    <>
      <p>
        Model nhận 3 file nguồn, lịch sử gần đây của phiên, diff và kết quả test
        khi có. Embedding chỉ nhận prompt mới.
      </p>
      {pair && (
        <div>
          <Button
            variant="tertiary"
            disabled={busy}
            onClick={() => {
              void open(pair.pair_id);
            }}
          >
            Tải lại
          </Button>
          <Button variant="tertiary" onClick={download}>
            Xuất JSON
          </Button>
        </div>
      )}
    </>
  );
}
