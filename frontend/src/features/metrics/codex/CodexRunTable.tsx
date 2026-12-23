"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { CodexRunDetails } from "./CodexRunDetails";
import { formatMetric, statusLabels, usesExperience, type CodexMetricRow } from "./codexMetricsModel";

export function CodexRunTable({rows}: {rows: CodexMetricRow[]}) {
  const [selected, setSelected] = useState("");
  const [page, setPage] = useState(0);
  const current = rows.find(row => row.sessionId + row.id === selected) ?? rows.at(-1);
  const experience = usesExperience(rows);
  const pages = Math.max(1, Math.ceil(rows.length / 15));
  const index = Math.min(page, pages - 1);
  const visible = [...rows].reverse().slice(index * 15, (index + 1) * 15);
  return <>
    <section className="metrics-panel codex-run-table" aria-label="Các bước Codex">
      <div className="metrics-panel-heading"><h2>Các bước đã ghi nhận</h2><span>{rows.length} bước</span></div>
      <div className="codex-metrics-table"><table><thead><tr>
        <th>Repo / phiên</th><th>Bước</th><th>Trạng thái</th><th>Request · Không / Có</th><th>{experience ? "Request có gợi ý" : "Bypass"}</th><th>Thời gian (s) · Không / Có</th>
      </tr></thead><tbody>{visible.map(row => <tr key={row.sessionId + row.id}
        data-selected={current === row}>
        <td>{row.projectId ?? "Control cũ"}<small>{row.sessionId.slice(0,8)}</small></td>
        <td><button type="button" onClick={() => setSelected(row.sessionId + row.id)} aria-pressed={current === row}>Bước {row.step}</button></td>
        <td>{statusLabels[row.status]}</td>
        <td>{formatMetric(row.branches.off.requests)} / {formatMetric(row.branches.verified.requests)}</td>
        <td>{formatMetric(experience ? row.branches.verified.adviceRequests : row.branches.verified.bypassed)}</td>
        <td>{formatMetric(row.branches.off.durationMs === null ? null : row.branches.off.durationMs/1000, 3)} / {formatMetric(row.branches.verified.durationMs === null ? null : row.branches.verified.durationMs/1000, 3)}</td>
      </tr>)}</tbody></table></div>
      {!rows.length && <p>Chưa có bước Codex trong bộ lọc này.</p>}
      {pages > 1 && <div className="codex-metrics-pagination"><Button variant="tertiary" disabled={index === 0} onClick={() => setPage(index-1)}>Trước</Button>
        <span>{index+1} / {pages}</span><Button variant="tertiary" disabled={index === pages-1} onClick={() => setPage(index+1)}>Sau</Button></div>}
    </section>
    {current && <CodexRunDetails row={current} />}
  </>;
}
