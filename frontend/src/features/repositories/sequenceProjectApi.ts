import { localProjectRequest, type OpenProject } from "./localProjectApi.ts";
import { isRepository, isRepositorySnapshot, RepositoryApiError, verifySourceContent, type SnapshotFile } from "./repositoryApi.ts";
import type { CodexBranch } from "../codex-agent/codexComparisonModel.ts";

export type SequenceProject = OpenProject & {sequence: {id: string; branch: CodexBranch}; location: string};

export async function sequenceProjectSnapshot(projectId: string, sequenceId: string, branch: CodexBranch, signal: AbortSignal): Promise<SequenceProject> {
  const value = await localProjectRequest({action:"sequence_snapshot",projectId,sequenceId,branch},signal);
  if (!value || value.project_id !== projectId || value.sequence?.id !== sequenceId || value.sequence?.branch !== branch ||
      !isRepository(value.repository) || !isRepositorySnapshot(value.snapshot,true) ||
      value.repository.repository_identity !== value.snapshot.repository_identity || typeof value.location !== "string")
    throw new RepositoryApiError(502);
  return value;
}

export async function readSequenceFile(projectId: string, sequenceId: string, branch: CodexBranch, snapshotId: string, file: SnapshotFile, signal: AbortSignal) {
  const value = await localProjectRequest({action:"sequence_read",projectId,sequenceId,branch,snapshotId,fileId:file.file_id},signal);
  if (!value || value.snapshot_id !== snapshotId || value.file_id !== file.file_id || value.encoding !== "base64" || typeof value.content !== "string")
    throw new RepositoryApiError(502);
  return verifySourceContent(value.content,file);
}
