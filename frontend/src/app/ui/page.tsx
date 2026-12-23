import type { Metadata } from "next";
import { UiLibrary } from "@/features/ui-library/UiLibrary";

export const metadata: Metadata = { title: "Thư viện UI · AgentiCache" };

export default function UiLibraryPage() {
  return <UiLibrary />;
}
