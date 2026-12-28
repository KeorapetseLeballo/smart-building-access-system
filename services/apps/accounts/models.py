from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from apps.common.ids import generate_cuid


class Role(models.TextChoices):
    PLATFORM_SUPER_ADMIN = "PLATFORM_SUPER_ADMIN", "Platform super admin"
    ADMIN = "ADMIN", "Organisation administrator"
    BUILDING_MANAGER = "BUILDING_MANAGER", "Building manager"
    RESIDENT = "RESIDENT", "Resident"
    SECURITY = "SECURITY", "Security"


class UserManager(BaseUserManager):
    def create_user(self, email: str, password: str | None = None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email).lower().strip()
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("role", Role.PLATFORM_SUPER_ADMIN)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.CharField(primary_key=True, max_length=36, default=generate_cuid, editable=False)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=40, blank=True, null=True)
    role = models.CharField(max_length=32, choices=Role.choices, db_index=True)
    organisation = models.ForeignKey(
        "buildings.Organisation",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="users",
        help_text="Required for organisation admins; optional context for others.",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    is_staff = models.BooleanField(default=False)
    supabase_user_id = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        unique=True,
        help_text="Supabase Auth user id when AUTH_PROVIDER=supabase",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name", "role"]

    class Meta:
        db_table = "users"
        ordering = ["full_name"]

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"
