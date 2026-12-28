from rest_framework import serializers

from apps.buildings.models import AccessPolicy, Building, Organisation


class OrganisationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organisation
        fields = ["id", "name", "is_active", "created_at", "updated_at"]


class OrganisationWriteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    is_active = serializers.BooleanField(required=False, default=True)


class AccessPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = AccessPolicy
        fields = [
            "id",
            "max_invitations_per_day",
            "delivery_validity_minutes",
            "visitor_code_length",
            "photo_retention_days",
            "max_visitor_stay_days",
            "updated_at",
        ]


class BuildingSerializer(serializers.ModelSerializer):
    access_policy = AccessPolicySerializer(read_only=True)
    residents_count = serializers.SerializerMethodField()
    organisation_id = serializers.CharField(read_only=True)
    organisation_name = serializers.SerializerMethodField()

    class Meta:
        model = Building
        fields = [
            "id",
            "organisation_id",
            "organisation_name",
            "name",
            "address",
            "latitude",
            "longitude",
            "geofence_radius_meters",
            "is_active",
            "created_at",
            "updated_at",
            "access_policy",
            "residents_count",
        ]

    def get_organisation_name(self, obj: Building) -> str | None:
        org = getattr(obj, "organisation", None)
        return org.name if org else None

    def get_residents_count(self, obj: Building) -> int:
        return obj.residents.count()


class BuildingWriteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    address = serializers.CharField(max_length=255)
    organisation_id = serializers.CharField(required=False, allow_null=True)
    latitude = serializers.FloatField(required=False, allow_null=True)
    longitude = serializers.FloatField(required=False, allow_null=True)
    geofence_radius_meters = serializers.IntegerField(required=False, allow_null=True, min_value=10)
    is_active = serializers.BooleanField(required=False)


class AccessPolicyWriteSerializer(serializers.Serializer):
    max_invitations_per_day = serializers.IntegerField(required=False, min_value=1)
    delivery_validity_minutes = serializers.IntegerField(required=False, min_value=5)
    visitor_code_length = serializers.IntegerField(required=False, min_value=4, max_value=10)
    photo_retention_days = serializers.IntegerField(required=False, min_value=1)
    max_visitor_stay_days = serializers.IntegerField(required=False, min_value=1)
