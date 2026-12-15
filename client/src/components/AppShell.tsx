import { Link, NavLink, Outlet } from "react-router-dom";
import { LogOut, Menu, X } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../lib/auth";
import { BrandMark } from "./BrandMark";
import { NotificationBell } from "./NotificationBell";

export type NavItem = { to: string; label: string };

export function AppShell({
  title,
  navItems,
}: {
  title: string;
  navItems: NavItem[];
}) {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);

  return (
    <div className="min-h-screen bg-offwhite">
      <div className="mx-auto flex min-h-screen max-w-7xl md:gap-6 md:px-6 md:py-6">
        <aside
          className={`fixed inset-y-0 left-0 z-40 w-72 bg-charcoal text-white transition-transform md:static md:translate-x-0 md:rounded-2xl ${
            open ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          <div className="flex h-full flex-col">
            <div className="border-b border-white/10 px-5 py-5">
              <BrandMark tone="onDark" showTagline markClassName="h-10 w-10" />
            </div>
            <nav className="flex-1 space-y-1 px-3 py-4">
              {navItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to.split("/").length <= 2}
                  onClick={() => setOpen(false)}
                  className={({ isActive }) =>
                    `block rounded-lg px-3 py-3 text-sm ${
                      isActive
                        ? "border-l-2 border-bronze bg-surface/5 text-white"
                        : "border-l-2 border-transparent text-white/70 hover:bg-surface/5 hover:text-white"
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
            <div className="border-t border-white/10 px-4 py-4">
              <p className="truncate text-sm font-medium">{user?.fullName}</p>
              <p className="text-xs uppercase tracking-wide text-white/55">
                {user?.role}
              </p>
              <button
                type="button"
                className="mt-3 flex w-full items-center gap-2 rounded-md px-2 py-2 text-sm text-white/70 hover:bg-surface/5 hover:text-white"
                onClick={logout}
              >
                <LogOut className="h-4 w-4" />
                Sign out
              </button>
            </div>
          </div>
        </aside>

        {open ? (
          <button
            type="button"
            aria-label="Close menu"
            className="fixed inset-0 z-30 bg-charcoal/40 md:hidden"
            onClick={() => setOpen(false)}
          />
        ) : null}

        <main className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-grey bg-surface/90 px-4 py-4 backdrop-blur md:rounded-2xl md:border">
            <button
              type="button"
              className="rounded-md border border-grey p-2 md:hidden"
              onClick={() => setOpen(true)}
            >
              {open ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
            <div>
              <h1 className="text-xl font-semibold text-charcoal">{title}</h1>
              <Link
                to="/"
                className="inline-flex items-center gap-1.5 text-xs text-muted"
              >
                <BrandMark variant="mark" tone="onLight" markClassName="h-4 w-4" />
                GatePass
              </Link>
            </div>
            {user?.role === "RESIDENT" ? <NotificationBell /> : null}
          </header>
          <div className="flex-1 px-4 py-5 md:px-0 md:py-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
