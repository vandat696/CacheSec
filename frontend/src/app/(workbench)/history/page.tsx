import { Suspense } from "react";
import type { Metadata } from "next";
import { CodexHistory } from "@/features/codex-history/CodexHistory";

export const metadata: Metadata = {title:"Lịch sử Codex · CacheSec"};
export default function HistoryPage() {
  return <Suspense><CodexHistory /></Suspense>;
}
