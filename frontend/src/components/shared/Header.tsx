import { useLocation } from "react-router";
import { ChevronDown, LogOut, Menu } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Avatar } from "@/components/shared/shared";
import { useAuth } from "@/features/auth/useAuth";

const titles: Record<string, string> = {
  "/dashboard": "Dashboard",
  "/assignments": "Asignaciones",
};

export function Header({ onOpenMenu }: { onOpenMenu: () => void }) {
  const { user, logout } = useAuth();
  const { pathname } = useLocation();

  return (
    <header className="topbar">
      <div className="flex items-center gap-3">
        <Button
          className="mobile-toggle"
          variant="ghost"
          size="icon"
          aria-label="Abrir menú"
          onClick={onOpenMenu}
        >
          <Menu />
        </Button>
        <span className="topbar-title">{titles[pathname]}</span>
      </div>
      {user && (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="topbar-user h-auto py-1" aria-label="Menú de usuario">
              <Avatar firstName={user.first_name} lastName={user.last_name} />
              <span className="user-name">
                {user.first_name} {user.last_name}
                <small>{user.email}</small>
              </span>
              <ChevronDown size={14} />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem onSelect={logout}>
              <LogOut />
              Cerrar sesión
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      )}
    </header>
  );
}
