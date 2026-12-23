import type { ComponentProps } from "react";
import { MetricsKpi } from "../MetricsKpi";
import { metricTotal, replacementRate, totalText, usesExperience, type CodexMetricRow } from "./codexMetricsModel";
import type { CodexBranch } from "../../codex-agent/codexComparisonModel";

export function CodexMetricCards({rows, branch}: {rows: CodexMetricRow[]; branch?: CodexBranch}) {
  const completed = rows.filter(row => row.status === "completed").length;
  const problems = rows.filter(row => ["failed", "interrupted", "incomplete"].includes(row.status)).length;
  const active = rows.filter(row => row.status === "running").length;
  const wallTimes = rows.flatMap(row => row.wallDurationMs === null ? [] : [row.wallDurationMs]);
  const wallTime = {value:wallTimes.length ? wallTimes.reduce((a,b)=>a+b,0) : null,observed:wallTimes.length,total:rows.length};
  const branchValue = (key: "requests" | "inputTokens" | "outputTokens" | "durationMs") =>
    branch ? totalText(metricTotal(rows, branch, key), key === "durationMs" ? "seconds" : "count")
      : `${totalText(metricTotal(rows, "off", key))} / ${totalText(metricTotal(rows, "verified", key))}`;
  const experience = usesExperience(rows);
  const advice = (key: "adviceRequests" | "matchedChoices" | "firstChoices") =>
    totalText(metricTotal(rows, "verified", key));
  const cards: readonly ComponentProps<typeof MetricsKpi>[] = branch ? [
    {label:"Prompt trong bộ lọc", value:String(rows.length), detail:branch === "off" ? "Không cache" : "Có cache", icon:"chat"},
    {label:"Request model thực", value:branchValue("requests"), detail:"Bao gồm request lỗi đã gửi model", icon:"spark"},
    {label:"Token vào / ra", value:`${branchValue("inputTokens")} / ${branchValue("outputTokens")}`, detail:"Số đo từng bước từ Codex", icon:"chart"},
    {label:"Tổng thời gian nhánh (s)", value:branchValue("durationMs"), detail:"Giữ cả bước lỗi có số đo", icon:"clock"},
  ] as const : [
    {label:"Bước prompt", value:String(rows.length), detail:`${completed} hoàn tất · ${active} đang chạy`, icon:"chat"},
    {label:"Request model thực", value:branchValue("requests"), detail:"Không cache / Có cache", icon:"spark"},
    experience ? {label:"Request có gợi ý", value:advice("adviceRequests"), detail:"Nhánh Có cache · HTTP 200", icon:"compare"} :
    {label:"Inference được thay", value:totalText(metricTotal(rows, "verified", "bypassed")), detail:"Nhánh Có cache", icon:"compare"},
    experience ? {label:"Tool đầu trùng gợi ý", value:`${advice("matchedChoices")} / ${advice("firstChoices")}`, detail:"Số trùng / số lựa chọn đầu", icon:"chart"} :
    {label:"Tỷ lệ request được thay", value:replacementRate(rows), detail:"Bypass / request qua gateway Có cache", icon:"chart"},
    {label:"Thời gian toàn các bước (s)", value:totalText(wallTime,"seconds"), detail:"Gồm điều phối và hai nhánh", icon:"clock"},
    {label:"Bước lỗi / dừng / chưa xong", value:String(problems), detail:`Trên ${rows.length} bước đã ghi nhận`, icon:"shield"},
  ] as const;
  return <section className={`metrics-kpis codex-metrics-kpis${branch ? "" : " metrics-kpis-overview"}`} aria-label="Chỉ số Codex">
    {cards.map(card => <MetricsKpi key={card.label} {...card} />)}
  </section>;
}
