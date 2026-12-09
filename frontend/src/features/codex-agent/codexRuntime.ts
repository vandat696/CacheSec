import "server-only";
import { resolve } from "node:path";
import { CodexProcessStore } from "./codexProcessStore";

const host = globalThis as typeof globalThis & {
  cachesecCodex?: CodexProcessStore;
};
export const codexStore = (host.cachesecCodex ??= new CodexProcessStore(
  resolve(process.cwd(), "../backend/.local"),
  resolve(process.cwd(), ".."),
));
