import { useEffect, useRef } from "react";
import type { AppNotification, NotificationWsMessage } from "../types/notifications";

function wsBaseUrl(): string {
  const explicit = import.meta.env.VITE_WS_URL as string | undefined;
  if (explicit) return explicit.replace(/\/$/, "");
  const api = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://127.0.0.1:8000/api/v1";
  try {
    const url = new URL(api);
    url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
    url.pathname = "";
    url.search = "";
    url.hash = "";
    return url.toString().replace(/\/$/, "");
  } catch {
    return "ws://127.0.0.1:8000";
  }
}

export function useNotificationSocket(
  enabled: boolean,
  onNotification: (notification: AppNotification) => void,
) {
  const handlerRef = useRef(onNotification);
  handlerRef.current = onNotification;

  useEffect(() => {
    if (!enabled) return;
    const token = localStorage.getItem("gatepass_access");
    if (!token) return;

    let closed = false;
    let socket: WebSocket | null = null;
    let attempt = 0;
    let timer: ReturnType<typeof setTimeout> | null = null;

    function connect() {
      if (closed) return;
      const url = `${wsBaseUrl()}/ws/notifications/?token=${encodeURIComponent(token!)}`;
      socket = new WebSocket(url);
      socket.onopen = () => {
        attempt = 0;
      };
      socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data) as NotificationWsMessage;
          if (data.event === "notification.created" && data.notification) {
            handlerRef.current(data.notification);
          }
        } catch {
          // ignore malformed payloads
        }
      };
      socket.onclose = () => {
        if (closed) return;
        attempt += 1;
        const delay = Math.min(30_000, 1000 * 2 ** Math.min(attempt, 5));
        timer = setTimeout(connect, delay);
      };
    }

    connect();

    return () => {
      closed = true;
      if (timer) clearTimeout(timer);
      socket?.close();
    };
  }, [enabled]);
}
