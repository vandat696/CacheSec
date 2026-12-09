import "server-only";
import { resolve } from "node:path";
import { LocalProjectStore } from "./localProjectStore";

const host = globalThis as typeof globalThis & {
  cachesecProjects?: LocalProjectStore;
};
export const localProjects = (host.cachesecProjects ??= new LocalProjectStore(
  resolve(process.cwd(), ".."),
));
