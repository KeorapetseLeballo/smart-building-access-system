from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsOrgAdminOrPlatform, IsOrgStaff, IsPlatformSuperAdmin
from apps.buildings.serializers import (
    AccessPolicySerializer,
    AccessPolicyWriteSerializer,
    BuildingSerializer,
    BuildingWriteSerializer,
    OrganisationSerializer,
    OrganisationWriteSerializer,
)
from apps.buildings.services import (
    assign_manager,
    assign_resident,
    assign_security,
    create_building,
    create_organisation,
    get_building,
    list_buildings,
    list_organisations,
    update_access_policy,
    update_building,
)
from apps.common.exceptions import GatePassError


class OrganisationListCreateView(APIView):
    permission_classes = [IsPlatformSuperAdmin]

    def get(self, request):
        return Response(OrganisationSerializer(list_organisations(request.user), many=True).data)

    def post(self, request):
        serializer = OrganisationWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        org = create_organisation(serializer.validated_data, request.user)
        return Response(OrganisationSerializer(org).data, status=status.HTTP_201_CREATED)


class BuildingListCreateView(APIView):
    permission_classes = [IsOrgStaff]

    def get(self, request):
        return Response(BuildingSerializer(list_buildings(request.user), many=True).data)

    def post(self, request):
        if not IsOrgAdminOrPlatform().has_permission(request, self):
            raise GatePassError("Only organisation or platform admins can create buildings", 403)
        serializer = BuildingWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        building = create_building(serializer.validated_data, request.user)
        return Response(BuildingSerializer(building).data, status=status.HTTP_201_CREATED)


class BuildingDetailView(APIView):
    permission_classes = [IsOrgStaff]

    def get(self, request, building_id: str):
        return Response(BuildingSerializer(get_building(building_id, actor=request.user)).data)

    def patch(self, request, building_id: str):
        serializer = BuildingWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        building = update_building(building_id, serializer.validated_data, request.user)
        return Response(BuildingSerializer(building).data)


class AccessPolicyView(APIView):
    permission_classes = [IsOrgStaff]

    def patch(self, request, building_id: str):
        serializer = AccessPolicyWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        policy = update_access_policy(building_id, serializer.validated_data, request.user)
        return Response(AccessPolicySerializer(policy).data)


class BuildingResidentAssignView(APIView):
    permission_classes = [IsOrgStaff]

    def post(self, request):
        building_id = request.data.get("building_id") or request.data.get("buildingId")
        user_id = request.data.get("user_id") or request.data.get("userId")
        unit_number = request.data.get("unit_number") or request.data.get("unitNumber")
        if not all([building_id, user_id, unit_number]):
            raise GatePassError("building_id, user_id and unit_number are required")
        assignment = assign_resident(building_id, user_id, unit_number, request.user)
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
    permission_classes = [IsOrgStaff]

    def post(self, request):
        building_id = request.data.get("building_id") or request.data.get("buildingId")
        user_id = request.data.get("user_id") or request.data.get("userId")
        if not all([building_id, user_id]):
            raise GatePassError("building_id and user_id are required")
        assignment = assign_security(building_id, user_id, request.user)
        return Response(
            {
                "id": assignment.id,
                "building_id": assignment.building_id,
                "user_id": assignment.user_id,
            },
            status=status.HTTP_201_CREATED,
        )


class BuildingManagerAssignView(APIView):
    permission_classes = [IsOrgAdminOrPlatform]

    def post(self, request):
        building_id = request.data.get("building_id") or request.data.get("buildingId")
        user_id = request.data.get("user_id") or request.data.get("userId")
        if not all([building_id, user_id]):
            raise GatePassError("building_id and user_id are required")
        assignment = assign_manager(building_id, user_id, request.user)
        return Response(
            {
                "id": assignment.id,
                "building_id": assignment.building_id,
                "user_id": assignment.user_id,
            },
            status=status.HTTP_201_CREATED,
        )
