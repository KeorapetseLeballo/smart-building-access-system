from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.serializers import (
    CreateDeliveryPassSerializer,
    CreateVisitorInvitationSerializer,
    InvitationSerializer,
)
from apps.access.services import (
    cancel_invitation,
    create_delivery_pass,
    create_visitor_invitation,
    get_resident_metrics,
    list_resident_invitations,
)
from apps.accounts.permissions import IsResident
from apps.common.exceptions import GatePassError


class InvitationListCreateView(APIView):
    permission_classes = [IsResident]

    def get(self, request):
        scope = request.query_params.get("scope", "all")
        invitations = list_resident_invitations(request.user.id, scope=scope)
        return Response(InvitationSerializer(invitations, many=True).data)

    def post(self, request):
        kind = request.data.get("kind")
        if kind == "delivery":
            serializer = CreateDeliveryPassSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            invitation, code = create_delivery_pass(request.user.id, serializer.validated_data)
        else:
            serializer = CreateVisitorInvitationSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            invitation, code = create_visitor_invitation(
                request.user.id, serializer.validated_data
            )
        invitation = (
            type(invitation)
            .objects.select_related("visitor", "building", "credential")
            .get(id=invitation.id)
        )
        return Response(
            {"invitation": InvitationSerializer(invitation).data, "code": code},
            status=status.HTTP_201_CREATED,
        )


class InvitationDetailView(APIView):
    permission_classes = [IsResident]

    def delete(self, request, invitation_id: str):
        invitation = cancel_invitation(request.user.id, invitation_id)
        invitation = (
            type(invitation)
            .objects.select_related("visitor", "building", "credential")
            .get(id=invitation.id)
        )
        return Response(InvitationSerializer(invitation).data)


class ResidentMetricsView(APIView):
    permission_classes = [IsResident]

    def get(self, request):
        metrics = get_resident_metrics(request.user.id)
        metrics["recent"] = InvitationSerializer(metrics["recent"], many=True).data
        return Response(metrics)
