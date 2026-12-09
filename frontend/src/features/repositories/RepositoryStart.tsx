import { Button } from "@/components/ui/Button";
import { ProjectFolderList } from "./ProjectFolderList";

export function RepositoryStart({ busy, onOpen, onOpenControl }: {
  busy: boolean;
  onOpen: (id: string) => void;
  onOpenControl: () => void;
}) {
  return (
    <section className="repository-start" aria-labelledby="repository-start-title">
      <h2 id="repository-start-title">Chọn repo</h2>
      {busy ? <p role="status">Đang mở repo…</p> : (
        <>
          <ProjectFolderList onOpen={onOpen} />
          <Button id="repository-start-control" variant="tertiary" onClick={onOpenControl}>
            Workflow báo giá
          </Button>
        </>
      )}
    </section>
  );
}
