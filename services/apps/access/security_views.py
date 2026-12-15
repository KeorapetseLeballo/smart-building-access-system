from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.security_services import (
    get_security_metrics,
    invitation_preview,
    list_inside,
    list_overdue,
    list_security_activity,
    lookup_access_code,
    record_entry,
    record_exit,
    record_exit_by_code,
    record_manual_entry,
)
from apps.access.serializers import (
    CodeEntrySerializer,
    CodeExitSerializer,
    CodeLookupSerializer,
    ExitSerializer,
    ManualEntrySerializer,
)
from apps.accounts.permissions import IsSecurity


def _client_ip(request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _page_params(request) -> tuple[int, int]:
    try:
        page = int(request.query_params.get("page", 1))
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = int(
            request.query_params.get("pageSize") or request.query_params.get("page_size", 20)
        )
    except (TypeError, ValueError):
        page_size = 20
    return page, page_size


class SecurityCodeLookupView(APIView):
    permission_classes = [IsSecurity]

    def post(self, request):
        serializer = CodeLookupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        preview = lookup_access_code(
            request.user,
            serializer.validated_data["code"],
            client_ip=_client_ip(request),
        )
        return Response(preview)


class SecurityCodeEntryView(APIView):
    permission_classes = [IsSecurity]

    def post(self, request):
        # Accept JSON or multipart; photo only via multipart.
        data = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        serializer = CodeEntrySerializer(data=data)
        serializer.is_valid(raise_exception=True)
        invitation, _event = record_entry(
            request.user,
            serializer.validated_data["code"],
            photo=serializer.validated_data.get("photo"),
            client_ip=_client_ip(request),
        )
        invitation = (
            type(invitation)
            .objects.select_related("visitor", "building", "resident", "credential")
            .get(id=invitation.id)
        )
        return Response(
            invitation_preview(invitation, can_enter=False, already_inside=True),
            status=status.HTTP_201_CREATED,
        )


class SecurityCodeExitView(APIView):
    permission_classes = [IsSecurity]

    def post(self, request):
        serializer = CodeExitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invitation = record_exit_by_code(
            request.user,
            serializer.validated_data["code"],
            client_ip=_client_ip(request),
        )
        invitation = (
            type(invitation)
            .objects.select_related("visitor", "building", "resident", "credential")
            .get(id=invitation.id)
        )
        return Response(invitation_preview(invitation, can_enter=False, already_inside=False))


class SecurityExitView(APIView):
    permission_classes = [IsSecurity]

    def post(self, request, invitation_id: str):
        serializer = ExitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invitation = record_exit(
            request.user,
            invitation_id,
            notes=serializer.validated_data.get("notes"),
        )
        invitation = (
            type(invitation)
            .objects.select_related("visitor", "building", "resident", "credential")
            .get(id=invitation.id)
        )
        return Response(invitation_preview(invitation, can_enter=False, already_inside=False))


class SecurityManualEntryView(APIView):
    permission_classes = [IsSecurity]

    def post(self, request, invitation_id: str):
        serializer = ManualEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invitation = record_manual_entry(
            request.user,
            invitation_id,
            serializer.validated_data["reason"],
        )
        invitation = (
            type(invitation)
            .objects.select_related("visitor", "building", "resident", "credential")
            .get(id=invitation.id)
        )
        return Response(
            invitation_preview(invitation, can_enter=False, already_inside=True),
            status=status.HTTP_201_CREATED,
        )


class SecurityMetricsView(APIView):
    permission_classes = [IsSecurity]

    def get(self, request):
        building_id = request.query_params.get("buildingId") or request.query_params.get(
            "building_id"
        )
        return Response(get_security_metrics(request.user, building_id or None))


class SecurityInsideView(APIView):
    permission_classes = [IsSecurity]

    def get(self, request):
        building_id = request.query_params.get("buildingId") or request.query_params.get(
            "building_id"
        )
        page, page_size = _page_params(request)
        return Response(
            list_inside(request.user, building_id or None, page=page, page_size=page_size)
        )


class SecurityOverdueView(APIView):
    permission_classes = [IsSecurity]

    def get(self, request):
        building_id = request.query_params.get("buildingId") or request.query_params.get(
            "building_id"
        )
        page, page_size = _page_params(request)
        return Response(
            list_overdue(request.user, building_id or None, page=page, page_size=page_size)
        )


class SecurityActivityView(APIView):
    permission_classes = [IsSecurity]

    def get(self, request):
        building_id = request.query_params.get("buildingId") or request.query_params.get(
            "building_id"
        )
        page, page_size = _page_params(request)
        return Response(
            list_security_activity(
                request.user, building_id or None, page=page, page_size=page_size
            )
        )
