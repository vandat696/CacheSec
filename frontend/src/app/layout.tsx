import type { Metadata } from "next";
import { AppShell } from "@/components/layout/AppShell";
import { ChatProvider } from "@/features/chat/ChatProvider";
import { DocumentsProvider } from "@/features/documents/DocumentsProvider";
import { ExperimentConfigProvider } from "@/features/experiment-config/ExperimentConfigProvider";
import "./globals.css";

export const metadata: Metadata = {
  title: "AgentiCache",
  description:
    "Cache kinh nghiệm thực thi giúp Coding Agent chọn công cụ và tệp phù hợp.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="vi" className="nui-theme">
      <body>
        <ChatProvider>
          <DocumentsProvider>
            <ExperimentConfigProvider>
              <AppShell>{children}</AppShell>
            </ExperimentConfigProvider>
          </DocumentsProvider>
        </ChatProvider>
      </body>
    </html>
  );
}
