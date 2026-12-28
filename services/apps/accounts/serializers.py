from rest_framework import serializers

from apps.accounts.models import Role, User


class BuildingAssignmentSerializer(serializers.Serializer):
    building_id = serializers.CharField()
    unit_number = serializers.CharField(max_length=40)


class UserPublicSerializer(serializers.ModelSerializer):
    building_residents = serializers.SerializerMethodField()
    building_security = serializers.SerializerMethodField()
    building_managers = serializers.SerializerMethodField()
    organisation_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "phone",
            "role",
            "is_active",
            "organisation_id",
            "organisation_name",
            "created_at",
            "updated_at",
            "building_residents",
            "building_security",
            "building_managers",
        ]

    def get_organisation_name(self, obj: User):
        org = getattr(obj, "organisation", None)
        return org.name if org else None

    def get_building_residents(self, obj: User):
        return [
            {
                "id": a.id,
                "unit_number": a.unit_number,
                "building": {"id": a.building.id, "name": a.building.name},
            }
            for a in obj.building_residents.all()
        ]

    def get_building_security(self, obj: User):
        return [
            {"id": a.id, "building": {"id": a.building.id, "name": a.building.name}}
            for a in obj.building_security.all()
        ]

    def get_building_managers(self, obj: User):
        return [
            {"id": a.id, "building": {"id": a.building.id, "name": a.building.name}}
            for a in obj.building_managers.all()
        ]


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()


class CreateUserSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8)
    full_name = serializers.CharField(max_length=120)
    phone = serializers.CharField(max_length=40, required=False, allow_null=True, allow_blank=True)
    role = serializers.ChoiceField(choices=[Role.RESIDENT, Role.SECURITY, Role.BUILDING_MANAGER])
    is_active = serializers.BooleanField(required=False, default=True)
    organisation_id = serializers.CharField(required=False, allow_null=True)
    building_assignments = BuildingAssignmentSerializer(many=True, required=False)
    building_ids = serializers.ListField(child=serializers.CharField(), required=False)


class UpdateUserSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False)
    password = serializers.CharField(min_length=8, required=False)
    full_name = serializers.CharField(max_length=120, required=False)
    phone = serializers.CharField(max_length=40, required=False, allow_null=True, allow_blank=True)
    is_active = serializers.BooleanField(required=False)
    building_assignments = BuildingAssignmentSerializer(many=True, required=False)
    building_ids = serializers.ListField(child=serializers.CharField(), required=False)
