"use client";

import { useImperativeHandle, useRef, useState, type Ref } from "react";
import { Button } from "@/components/ui/Button";
import { TextInput } from "@/components/ui/forms/TextInput";
import { RepositoryConnection } from "./RepositoryConnection";
import {
  RepositoryWorkspace,
  type RepositoryWorkspaceHandle,
} from "./RepositoryWorkspace";
import { useRepository } from "./useRepository";
import { OpenFolderDialog } from "./OpenFolderDialog";
import { OpenFileDialog } from "./OpenFileDialog";
import { LocalProjectWorkspace } from "./LocalProjectWorkspace";
import { RepositoryStart } from "./RepositoryStart";
import { SequenceWorkspace, type SequenceWorkspaceState } from "./SequenceWorkspace";

export function RepositoryPanel({
  ref,
  repo,
  sequence,
}: {
  ref?: Ref<RepositoryWorkspaceHandle>;
  repo: ReturnType<typeof useRepository>;
  sequence?: SequenceWorkspaceState;
}) {
  const [snapshotId, setSnapshotId] = useState("");
  const [picker, setPicker] = useState<"folder" | "file" | null>(null);
  const workspace = useRef<RepositoryWorkspaceHandle>(null);
  function requestLeave(action: () => void) {
    if (workspace.current) workspace.current.requestLeave(action);
    else action();
  }
  useImperativeHandle(ref, () => ({
    requestLeave,
    openProposal: (id) => workspace.current?.openProposal(id),
    openLocalChanges: (changes) =>
      workspace.current?.openLocalChanges?.(changes),
  }));
  return (
    <div
      className="repository-panel"
      data-connected={!!repo.repository}
      data-session-ready={repo.sessionReady}
      aria-busy={repo.busy}
    >
      <div className="repository-project-menu">
        <details className="repository-file-menu">
          <summary>File</summary>
          <div className="repository-project-options">
            <Button
              variant="tertiary"
              disabled={repo.busy || !repo.sessionReady}
              onClick={(event) => {
                event.currentTarget.closest("details")?.removeAttribute("open");
                setPicker("folder");
              }}
            >
              Mở folder/repo…
            </Button>
            <Button
              variant="tertiary"
              disabled={repo.busy || !repo.snapshot || !!sequence}
              onClick={(event) => {
                event.currentTarget.closest("details")?.removeAttribute("open");
                setPicker("file");
              }}
            >
              Mở tệp…
            </Button>
            {repo.projectId && !sequence && (
              <Button
                variant="tertiary"
                disabled={repo.busy}
                onClick={(event) => {
                  event.currentTarget
                    .closest("details")
                    ?.removeAttribute("open");
                  workspace.current?.newFile?.();
                }}
              >
                Tệp mới…
              </Button>
            )}
            {(!repo.repository || repo.projectId) && (
              <Button
                variant="tertiary"
                id="repository-open-control"
                disabled={repo.busy || !repo.sessionReady}
                onClick={(event) => {
                  event.currentTarget
                    .closest("details")
                    ?.removeAttribute("open");
                  requestLeave(() => {
                    void repo.connect();
                  });
                }}
              >
                Mở project Control
              </Button>
            )}
          </div>
        </details>
        {repo.projectId && <strong>{repo.projectId}</strong>}
      </div>
      <OpenFolderDialog
        open={picker === "folder"}
        onClose={() => setPicker(null)}
        onOpen={(id) =>
          requestLeave(() => {
            void repo.openFolder(id);
          })
        }
      />
      <OpenFileDialog
        open={picker === "file"}
        files={repo.snapshot?.files ?? []}
        onClose={() => setPicker(null)}
        onOpen={(file) => workspace.current?.openFile?.(file)}
      />
      {!repo.repository ? (
        repo.sessionReady ? (
          <RepositoryStart
            busy={repo.busy}
            onOpen={(id) => { void repo.openFolder(id); }}
            onOpenControl={() => { void repo.connect(); }}
          />
        ) : (
          <RepositoryConnection busy={repo.busy} onRetry={repo.retry} />
        )
      ) : (
        <>
          {!sequence && <div className="repository-project-menu">
            <details className="repository-open">
              <summary>Project</summary>
              <div className="repository-project-options">
                <Button
                  variant="tertiary"
                  id="repository-capture"
                  onClick={(event) => {
                    event.currentTarget
                      .closest("details")
                      ?.removeAttribute("open");
                    requestLeave(() => {
                      void repo.load();
                    });
                  }}
                  disabled={repo.busy}
                >
                  Mở lại mã nguồn
                </Button>
                {!repo.projectId && (
                  <form
                    onSubmit={(event) => {
                      event.preventDefault();
                      event.currentTarget
                        .closest("details")
                        ?.removeAttribute("open");
                      requestLeave(() => {
                        void repo.load(snapshotId);
                      });
                    }}
                  >
                    <TextInput
                      id="repository-snapshot-id"
                      label="Mở snapshot đã lưu"
                      value={snapshotId}
                      required
                      onChange={(event) => setSnapshotId(event.target.value)}
                    />
                    <Button
                      type="submit"
                      variant="secondary"
                      disabled={repo.busy || !snapshotId}
                    >
                      Mở
                    </Button>
                  </form>
                )}
              </div>
            </details>
            <details className="repository-reference">
              <summary>Thông tin project</summary>
              <dl>
                {repo.snapshot && (
                  <>
                    <dt>ID</dt>
                    <dd>{repo.snapshot.snapshot_id}</dd>
                  </>
                )}
                <dt>Repository</dt>
                <dd>{repo.repository.repository_identity}</dd>
                {repo.snapshot && (
                  <>
                    <dt>Manifest</dt>
                    <dd>{repo.snapshot.manifest_digest}</dd>
                    <dt>Profile</dt>
                    <dd>{repo.snapshot.source_profile_digest}</dd>
                  </>
                )}
              </dl>
            </details>
          </div>}
        </>
      )}
      {repo.error && (
        <div className="repository-error" role="alert">
          {repo.error}
          {repo.requestId && <small>Mã yêu cầu: {repo.requestId}</small>}
        </div>
      )}
      {repo.snapshot && repo.repository ? (
        sequence ? <SequenceWorkspace key={sequence.sequenceId+sequence.branch} {...sequence} ref={workspace} /> : repo.projectId ? (
          <LocalProjectWorkspace
            key={repo.projectId}
            repo={repo}
            ref={workspace}
          />
        ) : (
          <RepositoryWorkspace
            key={repo.snapshot.snapshot_id}
            repo={repo}
            ref={workspace}
          />
        )
      ) : (
        repo.repository && repo.busy && (
          <p className="repository-notice" role="status">
            Đang mở project…
          </p>
        )
      )}
    </div>
  );
}
