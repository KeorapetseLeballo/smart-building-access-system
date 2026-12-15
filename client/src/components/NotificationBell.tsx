import { Bell } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useNotificationSocket } from "../hooks/useNotificationSocket";
import { api } from "../lib/api";
import type { AppNotification } from "../types/notifications";

export function NotificationBell() {
  const [unread, setUnread] = useState(0);
  const [toast, setToast] = useState<AppNotification | null>(null);

  const refreshUnread = useCallback(async () => {
    const list = await api<AppNotification[]>("/notifications/?unread=1");
    setUnread(list.length);
  }, []);

  useEffect(() => {
    refreshUnread().catch(() => setUnread(0));
  }, [refreshUnread]);

  useNotificationSocket(true, (notification) => {
    setUnread((n) => n + 1);
    setToast(notification);
    window.setTimeout(() => setToast(null), 6000);
  });

  return (
    <div className="relative ml-auto">
      <Link
        to="/resident/notifications"
        className="relative inline-flex rounded-md border border-grey p-2 text-charcoal hover:bg-offwhite"
        aria-label="Notifications"
      >
        <Bell className="h-4 w-4" />
        {unread > 0 ? (
          <span className="absolute -right-1 -top-1 min-w-4 rounded-full bg-bronze px-1 text-center text-[10px] font-semibold text-white">
            {unread > 9 ? "9+" : unread}
          </span>
        ) : null}
      </Link>
      {toast ? (
        <div className="absolute right-0 top-full z-50 mt-2 w-72 rounded-xl border border-grey bg-surface p-3 shadow-lg">
          <p className="text-sm font-semibold text-charcoal">{toast.title}</p>
          <p className="mt-1 text-xs text-muted">{toast.body}</p>
        </div>
      ) : null}
    </div>
  );
}
