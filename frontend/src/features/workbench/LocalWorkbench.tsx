"use client";

import { useEffect, type ReactNode } from "react";
import { usePathname } from "next/navigation";
import { DeveloperWorkspace } from "../developer/DeveloperWorkspace";
import { localSessionEnded } from "../local-workspace/localWorkspaceClient";
import { writeViewReference } from "./viewReferences";

/** Workspace session; no credentials or source in browser storage. */
export function LocalWorkbench({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  useEffect(() => {
    const clear = () => {
      writeViewReference("proposal", null);
      writeViewReference("comparison", null);
    };
    window.addEventListener(localSessionEnded, clear);
    return () => {
      window.removeEventListener(localSessionEnded, clear);
    };
  }, []);
  return (
    <>
      <div data-workbench-view="workspace" hidden={pathname !== "/workspace"}>
        <DeveloperWorkspace />
      </div>
      {children}
    </>
  );
}
