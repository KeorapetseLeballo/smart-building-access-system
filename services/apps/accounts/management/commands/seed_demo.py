import json
import urllib.error
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import Role, User
from apps.buildings.models import AccessPolicy, Building, BuildingResident, BuildingSecurity

DEMO_PASSWORD = "Password123!"

DEMO_USERS = [
    ("admin@gatepass.local", "System Administrator", Role.ADMIN, "+27 11 000 0001"),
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
    """Create or look up a GoTrue user; return auth user id (UUID)."""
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
        # Already exists — list and match by email.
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
    help = "Seed demo users, buildings and assignments for local development"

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
            if link_supabase:
                self._link_existing_users()
                self.stdout.write(
                    self.style.SUCCESS("Linked existing demo users to Supabase Auth.")
                )
                return
            self.stdout.write("Demo data already present; skipping seed (use --force to reset).")
            return

        if options["force"]:
            User.objects.all().delete()
            Building.objects.all().delete()

        admin = User.objects.create_user(
            email="admin@gatepass.local",
            password=DEMO_PASSWORD,
            full_name="System Administrator",
            phone="+27 11 000 0001",
            role=Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )

        oakridge = Building.objects.create(
            name="Oakridge Residences",
            address="12 Rivonia Road, Sandton, Johannesburg",
            latitude=-26.1076,
            longitude=28.0567,
            geofence_radius_meters=150,
        )
        AccessPolicy.objects.create(building=oakridge)

        harbour = Building.objects.create(
            name="Harbour View Apartments",
            address="88 Beach Road, Sea Point, Cape Town",
            latitude=-33.915,
            longitude=18.3875,
            geofence_radius_meters=120,
        )
        AccessPolicy.objects.create(building=harbour)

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
            )
            BuildingSecurity.objects.create(building=building, user=user)

        if link_supabase:
            self._link_existing_users()

        self.stdout.write(self.style.SUCCESS("Seed complete."))
        self.stdout.write(f"Password for all demo users: {DEMO_PASSWORD}")
        self.stdout.write(f"Admin: {admin.email}")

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
