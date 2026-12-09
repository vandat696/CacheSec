import type { ComponentProps } from "react";
import { Icon } from "@/components/ui/Icon";

export function MetricsKpi({label,value,detail,icon}: {
  label: string;
  value: string;
  detail: string;
  icon: ComponentProps<typeof Icon>["name"];
}) {
  return <article className="metrics-kpi">
    <div><span>{label}</span><Icon name={icon} /></div>
    <strong title={value === "—" ? "Chưa đo" : undefined}>{value}</strong>
    <p>{detail}</p>
  </article>;
}
