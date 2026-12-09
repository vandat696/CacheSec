"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Button } from "../ui/Button";
import { ToastProvider } from "../ui/feedback/ToastProvider";
import { Icon } from "../ui/Icon";
import { useChat } from "@/features/chat/ChatProvider";
import { ChatSettings } from "@/features/chat/ChatSettings";
import { ChatMetrics } from "@/features/chat/ChatMetrics";
import { SidebarChat } from "@/features/chat/SidebarChat";

const navigation = [
  { href: "/workspace", label: "Workspace", icon: "code" },
  { href: "/history", label: "Lịch sử Codex", icon: "clock" },
  { href: "/metrics", label: "Số liệu", icon: "chart" },
  { href: "/documents", label: "Nguồn repo", icon: "book" },
  { href: "/setup", label: "Thiết lập", icon: "settings" },
  { href: "/", label: "Chat mô phỏng", icon: "chat" },
] as const;

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const chat = useChat();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(true);
  const sidebar = useRef<HTMLElement>(null);
  const toggle = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!drawerOpen) return;
    const previousOverflow = document.body.style.overflow;
    const toggleButton = toggle.current;
    document.body.style.overflow = "hidden";
    sidebar.current?.querySelector<HTMLElement>("a, button")?.focus();
    const keydown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        setDrawerOpen(false);
      }
      if (event.key !== "Tab") return;
      const controls = [
        ...(sidebar.current?.querySelectorAll<HTMLElement>(
          "a[href], button:not(:disabled)",
        ) ?? []),
      ].filter(
        (control) =>
          control.getClientRects().length > 0 && !control.closest("[inert]"),
      );
      if (!controls.length) return;
      const first = controls[0],
        last = controls[controls.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      }
      if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    const desktop = window.matchMedia("(min-width: 768px)");
    const resize = () => {
      if (desktop.matches) setDrawerOpen(false);
    };
    document.addEventListener("keydown", keydown);
    desktop.addEventListener("change", resize);
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener("keydown", keydown);
      desktop.removeEventListener("change", resize);
      toggleButton?.focus();
    };
  }, [drawerOpen]);

  return (
    <ToastProvider>
      <a href="#main-content" className="skip-link">
        Đến nội dung chính
      </a>
      <div className="app" data-sidebar-collapsed={sidebarCollapsed}>
        {drawerOpen && (
          <button
            type="button"
            className="scrim"
            aria-label="Đóng điều hướng"
            tabIndex={-1}
            onClick={() => setDrawerOpen(false)}
          />
        )}
        <aside
          className={`sidebar${drawerOpen ? " open" : ""}`}
          id="sidebar"
          ref={sidebar}
          aria-label="Điều hướng chính"
        >
          <div className="brand">
            <span className="brandmark">
              <Icon name="chat" />
            </span>
            <div className="brand-word">CacheSec</div>
            <button
              className="drawer-close"
              type="button"
              aria-label="Đóng điều hướng"
              onClick={() => setDrawerOpen(false)}
            >
              <Icon name="close" />
            </button>
          </div>
          <nav aria-label="Khu làm việc">
            {navigation.map((item) =>
              item.href === "/" ? (
                <SidebarChat
                  key={item.href}
                  active={pathname === "/"}
                  collapsed={sidebarCollapsed && !drawerOpen}
                  onNavigate={() => setDrawerOpen(false)}
                />
              ) : (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`nav${pathname === item.href ? " active" : ""}`}
                  aria-current={pathname === item.href ? "page" : undefined}
                  aria-label={item.label}
                  title={item.label}
                  onClick={() => setDrawerOpen(false)}
                >
                  <Icon name={item.icon} />
                  <span>{item.label}</span>
                </Link>
              ),
            )}
          </nav>
          <button
            type="button"
            id="sidebar-collapse-toggle"
            className="sidebar-collapse-toggle"
            aria-label={
              sidebarCollapsed ? "Mở rộng sidebar" : "Thu gọn sidebar"
            }
            title={sidebarCollapsed ? "Mở rộng sidebar" : "Thu gọn sidebar"}
            aria-controls="sidebar"
            aria-expanded={!sidebarCollapsed}
            onClick={() => setSidebarCollapsed((value) => !value)}
          >
            <Icon name="chevron" />
            <span>Thu gọn</span>
          </button>
        </aside>
        <div
          className={`workspace${pathname === "/" ? " chat-workspace-shell" : pathname === "/workspace" ? " ide-workspace-shell" : ""}`}
          inert={drawerOpen}
        >
          <header className={`topbar${pathname === "/" ? " chat-topbar" : ""}`}>
            <div className="row">
              <Button
                className="mobile-toggle icon-button"
                ref={toggle}
                variant="secondary"
                aria-label="Mở điều hướng"
                aria-controls="sidebar"
                aria-expanded={drawerOpen}
                onClick={() => setDrawerOpen(true)}
              >
                <Icon name="menu" />
              </Button>
              <span className="workspace-brand">CacheSec</span>
              {pathname === "/" && (
                <span className="quotation-note">Chat mô phỏng</span>
              )}
            </div>
            {pathname === "/" && (
              <div
                className="chat-topbar-actions"
                role="group"
                aria-label="Công cụ chat"
              >
                <ChatMetrics
                  key={`metrics-${chat.conversation.id}`}
                  conversation={chat.conversation}
                />
                <ChatSettings
                  key={chat.conversation.id}
                  mode={chat.conversation.mode}
                  disabled={chat.state.pending !== null}
                  onChange={chat.setMode}
                />
              </div>
            )}
          </header>
          <main id="main-content" tabIndex={-1}>
            {children}
          </main>
        </div>
      </div>
    </ToastProvider>
  );
}
