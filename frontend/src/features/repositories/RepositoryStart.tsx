import { ProjectFolderList } from "./ProjectFolderList";

export function RepositoryStart({ busy, onOpen }: {
  busy: boolean;
  onOpen: (id: string) => void;
}) {
  return (
    <section className="repository-start" aria-labelledby="repository-start-title">
      <h2 id="repository-start-title">Chọn repo</h2>
      {busy ? <p role="status">Đang mở repo…</p> : (
        <ProjectFolderList onOpen={onOpen} />
      )}
    </section>
  );
}
