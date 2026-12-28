import { useEffect, useState } from "react";
import { Outlet } from "react-router";
import { Header } from "@/components/shared/Header";
import { Sidebar } from "@/components/shared/Sidebar";

export function MainLayout() {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) {
      return;
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  return (
    <div className="app-shell">
      {open && <div className="mobile-backdrop" onClick={() => setOpen(false)} />}
      <Sidebar open={open} onClose={() => setOpen(false)} />
      <div className="app-body">
        <Header onOpenMenu={() => setOpen(true)} />
        <main className="main-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
