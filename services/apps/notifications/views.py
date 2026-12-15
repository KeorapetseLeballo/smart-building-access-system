from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.serializers import NotificationSerializer
from apps.notifications.services import list_notifications, mark_all_read, mark_read


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        unread = request.query_params.get("unread") in ("1", "true", "True")
        qs = list_notifications(request.user.id, unread_only=unread)
        return Response(NotificationSerializer(qs, many=True).data)


class NotificationMarkReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, notification_id: str):
        notification = mark_read(request.user.id, notification_id)
        return Response(NotificationSerializer(notification).data)


class NotificationMarkAllReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        count = mark_all_read(request.user.id)
        return Response({"marked": count}, status=status.HTTP_200_OK)
