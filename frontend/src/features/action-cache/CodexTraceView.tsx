"use client";

import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { useEffect, useRef, useState } from "react";
import { parseCodexTrace, type CodexTrace } from "./codexTrace";
import {
  initializeLocalWorkspace,
  localSessionEnded,
} from "../local-workspace/localWorkspaceClient";

const labels = {
  requested: "Yêu cầu",
  completed: "Hoàn tất",
  failed_or_unknown: "Lỗi / chưa rõ",
  unpaired: "Thiếu sự kiện đầu",
  other_item: "Ngoài bộ tool",
};
const status = {
  completed: "Hoàn tất",
  incomplete: "Thiếu sự kiện",
  failed: "Thất bại",
};

export function CodexTraceView() {
  const [trace, setTrace] = useState<CodexTrace | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const ticket = useRef(0);
  useEffect(() => {
    function ended() {
      ticket.current++;
      setTrace(null);
      setError("Phiên Workspace đã đóng.");
    }
    window.addEventListener(localSessionEnded, ended);
    return () => window.removeEventListener(localSessionEnded, ended);
  }, []);

  async function run() {
    if (busy) return;
    const current = ++ticket.current;
    setBusy(true);
    setTrace(null);
    setError("");
    try {
      if (!(await initializeLocalWorkspace()))
        throw new Error("Mở phiên Workspace local để chạy Codex.");
      const response = await fetch("/api/local-control/codex-observation", {
        method: "POST",
        credentials: "same-origin",
        redirect: "error",
        cache: "no-store",
        headers: {
          "X-CacheSec-Workspace": "1",
          "Idempotency-Key": crypto.randomUUID(),
        },
      });
      if (!response.ok) {
        const code = (await response.json()).code;
        if (code === "DEMO_DISABLED")
          throw new Error("Demo chưa được bật trên máy chạy Workspace.");
        if (response.status === 409)
          throw new Error("Phiên đang chạy hoặc yêu cầu đã được nhận.");
        if ([401, 403].includes(response.status))
          throw new Error("Phiên hết hạn hoặc thiếu quyền chạy Agent.");
        throw new Error(
          "Không lấy được báo cáo Codex. Kiểm tra đăng nhập CLI trên máy chạy Workspace.",
        );
      }
      const parsed = parseCodexTrace(await response.text());
      if (ticket.current === current) setTrace(parsed);
    } catch (cause) {
      if (ticket.current === current)
        setError(
          cause instanceof Error ? cause.message : "Chạy Codex thất bại.",
        );
    } finally {
      setBusy(false);
    }
  }

  async function open(file?: File) {
    const current = ++ticket.current;
    setTrace(null);
    setError("");
    if (!file) return;
    try {
      if (file.size > 1024 * 1024) throw new Error("FILE_TOO_LARGE");
      const parsed = parseCodexTrace(await file.text());
      if (ticket.current === current) setTrace(parsed);
    } catch {
      if (ticket.current === current)
        setError("Chọn báo cáo Codex JSON v1, tối đa 1 MB.");
    }
  }

  return (
    <div className="content-page metrics-workspace">
      <div className="metrics-panel-heading">
        <h1>Trace Codex</h1>
        <Link href="/metrics">Số liệu Workspace</Link>
      </div>
      <section className="metrics-panel">
        <p>
          Tìm và đọc hàm kiểm tra ngày hết hạn trong hai file mẫu. Dùng hạn mức
          Codex của máy này.
        </p>
        <Button type="button" disabled={busy} onClick={() => void run()}>
          {busy ? "Codex đang chạy…" : "Chạy demo Codex"}
        </Button>
      </section>
      <label>
        Mở báo cáo đã lưu{" "}
        <input
          type="file"
          accept=".json"
          disabled={busy}
          onChange={(e) => void open(e.target.files?.[0])}
        />
      </label>
      {error && <p role="alert">{error}</p>}
      {trace && (
        <section className="metrics-panel">
          <h2>{status[trace.status]}</h2>
          <p>
            {trace.cli_version} · Chế độ quan sát · 0 lượt suy luận được thay
          </p>
          <p>
            Token đầu vào: {trace.usage.input ?? "—"} · Đầu ra:{" "}
            {trace.usage.output ?? "—"}
          </p>
          <p className="metrics-footnote">Phiên {trace.run_id}</p>
          {!trace.events.length ? (
            <p>Không ghi nhận sự kiện tool.</p>
          ) : (
            <div className="metrics-table-scroll">
              <table className="metrics-turns-table">
                <thead>
                  <tr>
                    <th>Lần gọi</th>
                    <th>Tool</th>
                    <th>Sự kiện</th>
                    <th>Đích đọc</th>
                    <th>Dự đoán</th>
                  </tr>
                </thead>
                <tbody>
                  {trace.events.map((row, i) =>
                    row.event === "other_item" ? (
                      <tr key={i}>
                        <td colSpan={5}>{labels.other_item}</td>
                      </tr>
                    ) : (
                      <tr key={i}>
                        <td>{row.call ?? "—"}</td>
                        <td>{row.tool}</td>
                        <td>{labels[row.event]}</td>
                        <td>{row.target ?? "—"}</td>
                        <td>
                          {row.shadow === "abstain"
                            ? "Chưa đề xuất"
                            : (row.shadow ??
                              (row.agreed === undefined
                                ? "—"
                                : row.agreed
                                  ? "Khớp"
                                  : "Khác"))}
                        </td>
                      </tr>
                    ),
                  )}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
