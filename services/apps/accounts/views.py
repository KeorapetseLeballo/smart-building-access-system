from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.permissions import IsOrgStaff
from apps.accounts.serializers import (
    CreateUserSerializer,
    LoginSerializer,
    UpdateUserSerializer,
    UserPublicSerializer,
)
from apps.accounts.services import (
    create_user,
    get_dashboard_counts,
    get_user,
    list_users_by_role,
    update_user,
)
from apps.common.exceptions import GatePassError


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=serializer.validated_data["email"].lower().strip(),
            password=serializer.validated_data["password"],
        )
        if user is None or not user.is_active:
            raise GatePassError("Invalid email or password, or the account is inactive", 401)

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserPublicSerializer(user).data,
            }
        )


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = (
            type(request.user)
            .objects.select_related("organisation")
            .prefetch_related(
                "building_residents__building",
                "building_security__building",
                "building_managers__building",
            )
            .get(pk=request.user.pk)
        )
        return Response(UserPublicSerializer(user).data)


class UserListCreateView(APIView):
    permission_classes = [IsOrgStaff]

    def get(self, request):
        role = request.query_params.get("role")
        if role not in ("RESIDENT", "SECURITY", "BUILDING_MANAGER"):
            raise GatePassError("Query param role must be RESIDENT, SECURITY, or BUILDING_MANAGER")
        is_active_param = request.query_params.get("isActive") or request.query_params.get(
            "is_active"
        )
        is_active = None
        if is_active_param is not None:
            if str(is_active_param).lower() in ("true", "1"):
                is_active = True
            elif str(is_active_param).lower() in ("false", "0"):
                is_active = False
            else:
                raise GatePassError("Query param isActive must be true or false")
        users = list_users_by_role(role, request.user, is_active=is_active)
        return Response(UserPublicSerializer(users, many=True).data)

    def post(self, request):
        serializer = CreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = create_user(serializer.validated_data, request.user)
        user = get_user(user.id, actor=request.user)
        return Response(UserPublicSerializer(user).data, status=status.HTTP_201_CREATED)


class UserDetailView(APIView):
    permission_classes = [IsOrgStaff]

    def get(self, request, user_id: str):
        return Response(UserPublicSerializer(get_user(user_id, actor=request.user)).data)

    def patch(self, request, user_id: str):
        serializer = UpdateUserSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = update_user(user_id, serializer.validated_data, request.user)
        user = get_user(user.id, actor=request.user)
        return Response(UserPublicSerializer(user).data)


class DashboardView(APIView):
    permission_classes = [IsOrgStaff]

    def get(self, request):
        return Response(get_dashboard_counts(request.user))
