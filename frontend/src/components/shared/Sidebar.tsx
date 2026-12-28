import { NavLink } from "react-router";
import { CalendarDays, LayoutDashboard, LogOut, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Brand } from "@/components/shared/shared";
import { useAuth } from "@/features/auth/useAuth";

const navigation = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/assignments", label: "Asignaciones", icon: CalendarDays },
];

export function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { logout } = useAuth();

  return (
    <aside className={`app-sidebar ${open ? "open" : ""}`} aria-label="Navegación principal">
      <div className="relative">
        <Brand />
        <Button
          variant="ghost"
          size="icon"
          className="mobile-toggle absolute right-0 top-0"
          aria-label="Cerrar menú"
          onClick={onClose}
        >
          <X />
        </Button>
      </div>
      <div className="nav-caption">PRINCIPAL</div>
      <nav>
        {navigation.map((item) => (
          <NavLink key={item.to} to={item.to} onClick={onClose} className="nav-link">
            <item.icon />
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>
      <button type="button" className="nav-link mt-auto" onClick={logout}>
        <LogOut />
        <span>Cerrar sesión</span>
      </button>
    </aside>
  );
}
