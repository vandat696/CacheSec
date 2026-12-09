import type { CodexCacheMode } from "../codex-agent/codexModel.ts";

export type CodexHistoryScope = {
  owner: string;
  historyKey?: string;
  historyOwners?: string[];
};
export type CodexHistoryItem = {
  id: string;
  projectId?: string;
  snapshotId: string;
  cacheMode: CodexCacheMode;
  createdAt: number;
};
export type CodexHistoryFilter = { offset?: number; project?: string; mode?: string };
export type CodexHistoryPage = {
  items: CodexHistoryItem[];
  projects: string[];
  total: number;
  offset: number;
  limit: number;
};
export const codexModeLabels = {compare: "Cả hai", off: "Không cache", verified: "Có cache"};
