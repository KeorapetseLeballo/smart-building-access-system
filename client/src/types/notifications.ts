export type AppNotification = {
  id: string;
  type: string;
  title: string;
  body: string;
  readAt: string | null;
  createdAt: string;
};

export type NotificationWsMessage = {
  event: "notification.created";
  notification: AppNotification;
};
