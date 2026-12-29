from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenRefreshView

from apps.access.security_views import (
    SecurityActivityView,
    SecurityCodeEntryView,
    SecurityCodeExitView,
    SecurityCodeLookupView,
    SecurityExitView,
    SecurityInsideView,
    SecurityManualEntryView,
    SecurityMetricsView,
    SecurityOverdueView,
)
from apps.access.views import (
    InvitationDetailView,
    InvitationListCreateView,
    ResidentMetricsView,
)
from apps.accounts.views import (
    DashboardView,
    LoginView,
    MeView,
    UserDetailView,
    UserListCreateView,
)
from apps.buildings.views import (
    AccessPolicyView,
    BuildingDetailView,
    BuildingListCreateView,
    BuildingManagerAssignView,
    BuildingResidentAssignView,
    BuildingSecurityAssignView,
    OrganisationListCreateView,
)
from apps.notifications.views import (
    NotificationListView,
    NotificationMarkAllReadView,
    NotificationMarkReadView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/v1/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/v1/auth/login/", LoginView.as_view()),
    path("api/v1/auth/refresh/", TokenRefreshView.as_view()),
    path("api/v1/auth/me/", MeView.as_view()),
    path("api/v1/dashboard/", DashboardView.as_view()),
    path("api/v1/users/", UserListCreateView.as_view()),
    path("api/v1/users/<str:user_id>/", UserDetailView.as_view()),
    path("api/v1/organisations/", OrganisationListCreateView.as_view()),
    path("api/v1/buildings/", BuildingListCreateView.as_view()),
    path("api/v1/buildings/<str:building_id>/", BuildingDetailView.as_view()),
    path(
        "api/v1/buildings/<str:building_id>/access-policy/",
        AccessPolicyView.as_view(),
    ),
    path("api/v1/building-residents/", BuildingResidentAssignView.as_view()),
    path("api/v1/building-security/", BuildingSecurityAssignView.as_view()),
    path("api/v1/building-managers/", BuildingManagerAssignView.as_view()),
    path("api/v1/invitations/", InvitationListCreateView.as_view()),
    path("api/v1/invitations/<str:invitation_id>/", InvitationDetailView.as_view()),
    path("api/v1/resident/metrics/", ResidentMetricsView.as_view()),
    path("api/v1/security/codes/lookup/", SecurityCodeLookupView.as_view()),
    path("api/v1/security/codes/entry/", SecurityCodeEntryView.as_view()),
    path("api/v1/security/codes/exit/", SecurityCodeExitView.as_view()),
    path(
        "api/v1/security/invitations/<str:invitation_id>/exit/",
        SecurityExitView.as_view(),
    ),
    path("api/v1/notifications/", NotificationListView.as_view()),
    path("api/v1/notifications/read-all/", NotificationMarkAllReadView.as_view()),
    path(
        "api/v1/notifications/<str:notification_id>/read/",
        NotificationMarkReadView.as_view(),
    ),
    path(
        "api/v1/security/invitations/<str:invitation_id>/manual-entry/",
        SecurityManualEntryView.as_view(),
    ),
    path("api/v1/security/metrics/", SecurityMetricsView.as_view()),
    path("api/v1/security/inside/", SecurityInsideView.as_view()),
    path("api/v1/security/overdue/", SecurityOverdueView.as_view()),
    path("api/v1/security/activity/", SecurityActivityView.as_view()),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
