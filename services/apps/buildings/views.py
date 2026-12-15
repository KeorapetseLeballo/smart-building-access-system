from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin
from apps.buildings.serializers import (
    AccessPolicySerializer,
    AccessPolicyWriteSerializer,
    BuildingSerializer,
    BuildingWriteSerializer,
)
from apps.buildings.services import (
    assign_resident,
    assign_security,
    create_building,
    get_building,
    list_buildings,
    update_access_policy,
    update_building,
)
from apps.common.exceptions import GatePassError


class BuildingListCreateView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return Response(BuildingSerializer(list_buildings(), many=True).data)

    def post(self, request):
        serializer = BuildingWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        building = create_building(serializer.validated_data, request.user.id)
        return Response(BuildingSerializer(building).data, status=status.HTTP_201_CREATED)


class BuildingDetailView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request, building_id: str):
        return Response(BuildingSerializer(get_building(building_id)).data)

    def patch(self, request, building_id: str):
        serializer = BuildingWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        building = update_building(building_id, serializer.validated_data, request.user.id)
        return Response(BuildingSerializer(building).data)


class AccessPolicyView(APIView):
    permission_classes = [IsAdmin]

    def patch(self, request, building_id: str):
        serializer = AccessPolicyWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        policy = update_access_policy(building_id, serializer.validated_data, request.user.id)
        return Response(AccessPolicySerializer(policy).data)


class BuildingResidentAssignView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        building_id = request.data.get("building_id")
        user_id = request.data.get("user_id")
        unit_number = request.data.get("unit_number")
        if not all([building_id, user_id, unit_number]):
            raise GatePassError("building_id, user_id and unit_number are required")
        assignment = assign_resident(building_id, user_id, unit_number, request.user.id)
        return Response(
            {
                "id": assignment.id,
                "building_id": assignment.building_id,
                "user_id": assignment.user_id,
                "unit_number": assignment.unit_number,
            },
            status=status.HTTP_201_CREATED,
        )


class BuildingSecurityAssignView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        building_id = request.data.get("building_id")
        user_id = request.data.get("user_id")
        if not all([building_id, user_id]):
            raise GatePassError("building_id and user_id are required")
        assignment = assign_security(building_id, user_id, request.user.id)
        return Response(
            {
                "id": assignment.id,
                "building_id": assignment.building_id,
                "user_id": assignment.user_id,
            },
            status=status.HTTP_201_CREATED,
        )
