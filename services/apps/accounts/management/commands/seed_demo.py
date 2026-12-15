from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Role, User
from apps.buildings.models import AccessPolicy, Building, BuildingResident, BuildingSecurity


class Command(BaseCommand):
    help = "Seed demo users, buildings and assignments for local development"

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Delete existing demo data and reseed",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if User.objects.filter(email="admin@gatepass.local").exists() and not options["force"]:
            self.stdout.write("Demo data already present; skipping seed (use --force to reset).")
            return

        if options["force"]:
            User.objects.all().delete()
            Building.objects.all().delete()

        admin = User.objects.create_user(
            email="admin@gatepass.local",
            password="Password123!",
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
                password="Password123!",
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
                password="Password123!",
                full_name=name,
                role=Role.SECURITY,
            )
            BuildingSecurity.objects.create(building=building, user=user)

        self.stdout.write(self.style.SUCCESS("Seed complete."))
        self.stdout.write("Password for all demo users: Password123!")
        self.stdout.write(f"Admin: {admin.email}")
