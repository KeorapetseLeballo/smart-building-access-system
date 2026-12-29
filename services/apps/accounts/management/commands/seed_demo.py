import json
import urllib.error
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import Role, User
from apps.buildings.models import (
    AccessPolicy,
    Building,
    BuildingManager,
    BuildingResident,
    BuildingSecurity,
    Organisation,
)

DEMO_PASSWORD = "Password123!"

DEMO_USERS = [
    ("platform@gatepass.local", "Platform Super Admin", Role.PLATFORM_SUPER_ADMIN, None),
    ("admin@gatepass.local", "Organisation Administrator", Role.ADMIN, "+27 11 000 0001"),
    ("manager@gatepass.local", "Oakridge Building Manager", Role.BUILDING_MANAGER, None),
    ("resident1@gatepass.local", "Lebo Molefe", Role.RESIDENT, None),
    ("resident2@gatepass.local", "Sarah Botha", Role.RESIDENT, None),
    ("resident3@gatepass.local", "Johan van Wyk", Role.RESIDENT, None),
    ("resident4@gatepass.local", "Naledi Dlamini", Role.RESIDENT, None),
    ("security1@gatepass.local", "Thabo Nkosi", Role.SECURITY, None),
    ("security2@gatepass.local", "Ayesha Patel", Role.SECURITY, None),
]


def _supabase_admin_headers() -> dict[str, str]:
    service_key = getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "") or ""
    if not settings.SUPABASE_URL or not service_key:
        raise CommandError(
            "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required for --link-supabase "
            "(copy service_role / secret key from `supabase status`)."
        )
    return {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
    }


def _ensure_supabase_auth_user(email: str, password: str) -> str:
    base = settings.SUPABASE_URL.rstrip("/")
    headers = _supabase_admin_headers()
    payload = json.dumps(
        {
            "email": email,
            "password": password,
            "email_confirm": True,
        }
    ).encode()

    req = urllib.request.Request(
        f"{base}/auth/v1/admin/users",
        data=payload,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode())
            user_id = body.get("id")
            if not user_id:
                raise CommandError(f"Supabase create user response missing id for {email}")
            return str(user_id)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode() if exc.fp else ""
        if exc.code in (400, 422) and "already" in detail.lower():
            return _find_supabase_user_id(email)
        raise CommandError(
            f"Supabase Auth admin create failed for {email}: {exc.code} {detail}"
        ) from exc


def _find_supabase_user_id(email: str) -> str:
    base = settings.SUPABASE_URL.rstrip("/")
    headers = _supabase_admin_headers()
    req = urllib.request.Request(
        f"{base}/auth/v1/admin/users?page=1&per_page=200",
        headers=headers,
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode() if exc.fp else ""
        raise CommandError(f"Supabase Auth admin list failed: {exc.code} {detail}") from exc

    users = body.get("users") if isinstance(body, dict) else body
    if not isinstance(users, list):
        raise CommandError("Unexpected Supabase admin users response")
    needle = email.lower().strip()
    for row in users:
        if (row.get("email") or "").lower().strip() == needle:
            return str(row["id"])
    raise CommandError(f"Supabase Auth user not found after create conflict: {email}")


class Command(BaseCommand):
    help = "Seed demo users, organisations, buildings and assignments for local development"

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Delete existing demo data and reseed",
        )
        parser.add_argument(
            "--link-supabase",
            action="store_true",
            help=(
                "Create matching users in local Supabase Auth and set User.supabase_user_id "
                "(requires SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY)"
            ),
        )

    @transaction.atomic
    def handle(self, *args, **options):
        link_supabase = options["link_supabase"]
        if User.objects.filter(email="admin@gatepass.local").exists() and not options["force"]:
            self._repair_org_admin_links()
            self._ensure_missing_demo_staff()
            if link_supabase:
                self._link_existing_users()
                self._ensure_storage_bucket()
                self.stdout.write(
                    self.style.SUCCESS("Linked existing demo users to Supabase Auth.")
                )
                return
            self.stdout.write("Demo data already present; skipping seed (use --force to reset).")
            return

        photo_paths: list[str] = []
        if options["force"]:
            from apps.access.models import (
                AccessCredential,
                AccessEvent,
                Invitation,
                Visitor,
                VisitorPhoto,
            )
            from apps.notifications.models import Notification

            photo_paths = [
                path for path in VisitorPhoto.objects.values_list("storage_path", flat=True) if path
            ]
            VisitorPhoto.objects.all().delete()
            AccessEvent.objects.all().delete()
            AccessCredential.objects.all().delete()
            Invitation.objects.all().delete()
            Visitor.objects.all().delete()
            Notification.objects.all().delete()
            # AuditLog is append-only — leave historical rows
            User.objects.all().delete()
            Building.objects.all().delete()
            Organisation.objects.all().delete()

        org = Organisation.objects.create(name="Africrest Properties", is_active=True)

        platform = User.objects.create_user(
            email="platform@gatepass.local",
            password=DEMO_PASSWORD,
            full_name="Platform Super Admin",
            role=Role.PLATFORM_SUPER_ADMIN,
            is_staff=True,
            is_superuser=True,
        )

        admin = User.objects.create_user(
            email="admin@gatepass.local",
            password=DEMO_PASSWORD,
            full_name="Organisation Administrator",
            phone="+27 11 000 0001",
            role=Role.ADMIN,
            organisation=org,
            is_staff=True,
        )

        oakridge = Building.objects.create(
            organisation=org,
            name="Oakridge Residences",
            address="12 Rivonia Road, Sandton, Johannesburg",
            latitude=-26.1076,
            longitude=28.0567,
            geofence_radius_meters=150,
        )
        AccessPolicy.objects.create(building=oakridge)

        harbour = Building.objects.create(
            organisation=org,
            name="Harbour View Apartments",
            address="88 Beach Road, Sea Point, Cape Town",
            latitude=-33.915,
            longitude=18.3875,
            geofence_radius_meters=120,
        )
        AccessPolicy.objects.create(building=harbour)

        manager = User.objects.create_user(
            email="manager@gatepass.local",
            password=DEMO_PASSWORD,
            full_name="Oakridge Building Manager",
            role=Role.BUILDING_MANAGER,
            organisation=org,
        )
        BuildingManager.objects.create(building=oakridge, user=manager)

        residents = [
            ("resident1@gatepass.local", "Lebo Molefe", oakridge, "A1204"),
            ("resident2@gatepass.local", "Sarah Botha", oakridge, "B305"),
            ("resident3@gatepass.local", "Johan van Wyk", harbour, "7C"),
            ("resident4@gatepass.local", "Naledi Dlamini", harbour, "12A"),
        ]
        for email, name, building, unit in residents:
            user = User.objects.create_user(
                email=email,
                password=DEMO_PASSWORD,
                full_name=name,
                role=Role.RESIDENT,
                organisation=org,
            )
            BuildingResident.objects.create(building=building, user=user, unit_number=unit)

        for email, name, building in [
            ("security1@gatepass.local", "Thabo Nkosi", oakridge),
            ("security2@gatepass.local", "Ayesha Patel", harbour),
        ]:
            user = User.objects.create_user(
                email=email,
                password=DEMO_PASSWORD,
                full_name=name,
                role=Role.SECURITY,
                organisation=org,
            )
            BuildingSecurity.objects.create(building=building, user=user)

        if photo_paths:
            transaction.on_commit(lambda paths=photo_paths: self._delete_stored_photos(paths))

        if link_supabase:
            self._link_existing_users()
            self._ensure_storage_bucket()

        self.stdout.write(self.style.SUCCESS("Seed complete."))
        self.stdout.write(f"Password for all demo users: {DEMO_PASSWORD}")
        self.stdout.write(f"Platform: {platform.email}")
        self.stdout.write(f"Org admin: {admin.email}")
        self.stdout.write(f"Building manager: {manager.email}")

    def _repair_org_admin_links(self) -> None:
        """Attach organisation admins that have no organisation_id (e.g. pre-org seed)."""
        org = Organisation.objects.order_by("created_at").first()
        if org is None:
            org = Organisation.objects.create(name="Africrest Properties", is_active=True)
            self.stdout.write(f"Created organisation {org.name}")
        orphaned = User.objects.filter(role=Role.ADMIN, organisation_id__isnull=True)
        count = orphaned.update(organisation_id=org.id)
        if count:
            self.stdout.write(
                self.style.WARNING(f"Linked {count} organisation admin(s) to {org.name} ({org.id})")
            )

    def _ensure_missing_demo_staff(self) -> None:
        """Create missing platform/manager demo accounts without resetting existing rows."""
        org = Organisation.objects.order_by("created_at").first()
        if org is None:
            org = Organisation.objects.create(name="Africrest Properties", is_active=True)

        platform, created = User.objects.get_or_create(
            email="platform@gatepass.local",
            defaults={
                "full_name": "Platform Super Admin",
                "role": Role.PLATFORM_SUPER_ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            platform.set_password(DEMO_PASSWORD)
            platform.save(update_fields=["password", "updated_at"])
            self.stdout.write("Created missing demo user platform@gatepass.local")

        manager, created = User.objects.get_or_create(
            email="manager@gatepass.local",
            defaults={
                "full_name": "Oakridge Building Manager",
                "role": Role.BUILDING_MANAGER,
                "organisation": org,
            },
        )
        if created:
            manager.set_password(DEMO_PASSWORD)
            manager.save(update_fields=["password", "updated_at"])
            self.stdout.write("Created missing demo user manager@gatepass.local")
        elif manager.organisation_id is None:
            manager.organisation = org
            manager.save(update_fields=["organisation", "updated_at"])

        oakridge = (
            Building.objects.filter(name="Oakridge Residences").first()
            or Building.objects.order_by("created_at").first()
        )
        if (
            oakridge
            and not BuildingManager.objects.filter(building=oakridge, user=manager).exists()
        ):
            BuildingManager.objects.create(building=oakridge, user=manager)
            self.stdout.write(f"Assigned {manager.email} to {oakridge.name}")

    def _delete_stored_photos(self, paths: list[str]) -> None:
        from apps.access.services.storage import delete_visitor_photo_bytes

        for path in paths:
            delete_visitor_photo_bytes(path)

    def _ensure_storage_bucket(self) -> None:
        try:
            from apps.access.services.storage import ensure_visitor_photos_bucket

            ensure_visitor_photos_bucket()
            self.stdout.write("Ensured private visitor-photos storage bucket (if Mode B).")
        except Exception as exc:  # noqa: BLE001 — seed should not fail hard on storage
            self.stdout.write(self.style.WARNING(f"Storage bucket skip: {exc}"))

    def _link_existing_users(self) -> None:
        emails = [email for email, *_ in DEMO_USERS]
        for email in emails:
            user = User.objects.filter(email=email).first()
            if user is None:
                self.stdout.write(self.style.WARNING(f"Skip link; Django user missing: {email}"))
                continue
            auth_id = _ensure_supabase_auth_user(email, DEMO_PASSWORD)
            if user.supabase_user_id != auth_id:
                user.supabase_user_id = auth_id
                user.save(update_fields=["supabase_user_id", "updated_at"])
                self.stdout.write(f"Linked {email} → {auth_id}")
            else:
                self.stdout.write(f"Already linked {email}")
