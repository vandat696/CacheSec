import {
  isRepository,
  isRepositorySnapshot,
  RepositoryApiError,
  verifySourceContent,
  type Repository,
  type RepositorySnapshot,
  type SnapshotFile,
} from "./repositoryApi.ts";

export type ProjectFolder = { id: string; name: string };

export function validNewProjectName(name: string): boolean {
  return /^[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}$/.test(name) && !name.includes("..") && !name.endsWith(".") &&
    !/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(name) &&
    !["node_modules", "__pycache__", "venv", "env", "dist", "build", "coverage", "test-results", "secrets", "credentials", "tasks", "research"].includes(name.toLowerCase());
}

export async function createProjectFolder(projectId: string, key: string): Promise<ProjectFolder> {
  const folder = await localProjectRequest({action: "create", projectId, key});
  if (!folder || folder.id !== projectId || folder.name !== projectId)
    throw new RepositoryApiError(502, undefined, "PROJECT_CREATE_UNKNOWN");
  return folder;
}
export type OpenProject = {
  project_id: string;
  repository: Repository;
  snapshot: RepositorySnapshot;
};
export type SavedProject = {
  binding: OpenProject;
  file: {
    snapshot_id: string;
    file_id: string;
    encoding: "base64";
    content: string;
  };
};

export async function saveProjectFile(
  projectId: string,
  snapshotId: string,
  path: string,
  content: string,
  key: string,
): Promise<SavedProject> {
  const saved = (await localProjectRequest({
    action: "write",
    snapshotId,
    path,
    content,
    key,
  })) as SavedProject;
  binding(saved.binding, projectId);
  const file = saved.binding.snapshot.files.find(
    (file) => file.file_id === saved.file?.file_id && file.path === path,
  );
  if (
    !file ||
    saved.file.snapshot_id !== saved.binding.snapshot.snapshot_id ||
    saved.file.encoding !== "base64" ||
    typeof saved.file.content !== "string" ||
    saved.file.content.length > 4 * Math.ceil(file.byte_size / 3)
  )
    throw new RepositoryApiError(502);
  await verifySourceContent(saved.file.content, file);
  return saved;
}

export async function localProjectRequest(body: object, signal?: AbortSignal) {
  const response = await fetch("/api/local-control/projects", {
    method: "POST",
    credentials: "same-origin",
    redirect: "error",
    cache: "no-store",
    signal,
    headers: {
      "Content-Type": "application/json",
      "X-CacheSec-Workspace": "1",
    },
    body: JSON.stringify(body),
  });
  const value = await response.json();
  if (!response.ok)
    throw new RepositoryApiError(response.status, undefined, value.error);
  return value.data;
}

export async function listProjectFolders(
  signal?: AbortSignal,
): Promise<ProjectFolder[]> {
  const data = await localProjectRequest({ action: "list" }, signal);
  if (
    !Array.isArray(data) ||
    data.length > 256 ||
    data.some(
      (item) =>
        !item ||
        typeof item.id !== "string" ||
        !/^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$/.test(item.id) ||
        typeof item.name !== "string",
    )
  )
    throw new RepositoryApiError(502);
  return data;
}

function binding(value: OpenProject, projectId: string): OpenProject {
  if (
    !value ||
    value.project_id !== projectId ||
    !isRepository(value.repository) ||
    !isRepositorySnapshot(value.snapshot, true) ||
    value.repository.repository_identity !== value.snapshot.repository_identity
  )
    throw new RepositoryApiError(502);
  return value;
}

export class LocalProjectHttpClient {
  private opened: OpenProject | null = null;
  private readonly projectId: string;
  constructor(projectId: string) {
    this.projectId = projectId;
  }
  async capture(signal: AbortSignal) {
    this.opened = binding(
      await localProjectRequest(
        { action: "open", projectId: this.projectId },
        signal,
      ),
      this.projectId,
    );
    return this.opened.snapshot;
  }
  async describe() {
    if (!this.opened) throw new RepositoryApiError(404);
    return this.opened.repository;
  }
  async get(snapshotId: string, signal: AbortSignal) {
    this.opened = binding(
      await localProjectRequest({ action: "snapshot", snapshotId }, signal),
      this.projectId,
    );
    return this.opened.snapshot;
  }
  async readFile(snapshotId: string, file: SnapshotFile, signal: AbortSignal) {
    const data = await localProjectRequest(
      { action: "read", snapshotId, fileId: file.file_id },
      signal,
    );
    if (
      !data ||
      data.snapshot_id !== snapshotId ||
      data.file_id !== file.file_id ||
      data.encoding !== "base64" ||
      typeof data.content !== "string" ||
      data.content.length > 4 * Math.ceil(file.byte_size / 3) ||
      !/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(
        data.content,
      )
    )
      throw new RepositoryApiError(502);
    return verifySourceContent(data.content, file);
  }
}
